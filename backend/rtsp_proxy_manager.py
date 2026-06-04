#!/usr/bin/env python3
"""
C.SENSE RTSP Proxy Server - Public Camera Access
Extends existing backend with RTSP streaming capabilities
"""

import asyncio
import aiohttp
from aiohttp import web
import aiofiles
import subprocess
import os
import json
import logging
import hashlib
import time
from pathlib import Path
from typing import Dict, List, Optional
import threading
import psutil
import cv2

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class RTSPProxyManager:
    def __init__(self, port=8054, streams_dir="/var/www/csense/streams"):
        self.port = port
        self.streams_dir = Path(streams_dir)
        self.streams_dir.mkdir(parents=True, exist_ok=True)
        
        # Camera configurations storage
        self.cameras = {}
        self.active_streams = {}
        self.ddns_api = "https://dns.csense.airivu.in/api"
        
        # Stream configurations
        self.stream_configs = {
            'hikvision': {
                'main': '/Streaming/Channels/101',
                'sub': '/Streaming/Channels/102'
            },
            'dahua': {
                'main': '/cam/realmonitor?channel=1&subtype=0',
                'sub': '/cam/realmonitor?channel=1&subtype=1'
            },
            'generic': {
                'main': '/live',
                'sub': '/stream2'
            }
        }
    
    def generate_camera_domain(self, camera_id: str) -> str:
        """Generate public domain for camera"""
        clean_id = camera_id.lower().replace('_', '-').replace(' ', '-')
        return f"{clean_id}.cameras.csense.airivu.in"
    
    def generate_rtsp_urls(self, camera_id: str, ip: str, username: str, password: str, port: int = 554, brand: str = 'hikvision') -> Dict[str, str]:
        """Generate RTSP URLs for different camera brands"""
        public_domain = self.generate_camera_domain(camera_id)
        
        urls = {}
        brand_config = self.stream_configs.get(brand, self.stream_configs['hikvision'])
        
        for stream_type, path in brand_config.items():
            urls[f"{stream_type}_stream"] = f"rtsp://{username}:{password}@{public_domain}:{port}{path}"
            urls[f"{stream_type}_local"] = f"rtsp://{username}:{password}@{ip}:{port}{path}"
        
        return urls
    
    async def register_camera_with_ddns(self, camera_id: str, camera_ip: str) -> Dict:
        """Register camera domain with DDNS"""
        try:
            hostname = self.generate_camera_domain(camera_id).replace('.cameras.csense.airivu.in', '')
            auth_token = hashlib.sha256(f"{hostname}csense2024".encode()).hexdigest()[:16]
            
            async with aiohttp.ClientSession() as session:
                async with session.get(f"{self.ddns_api}/update", params={
                    'hostname': hostname,
                    'myip': camera_ip,
                    'auth': auth_token
                }) as response:
                    if response.status == 200:
                        result = await response.json()
                        return {
                            'success': True,
                            'domain': self.generate_camera_domain(camera_id),
                            'hostname': hostname
                        }
                    else:
                        return {'success': False, 'error': f'DDNS registration failed: {response.status}'}
        except Exception as e:
            logger.error(f"DDNS registration error: {e}")
            return {'success': False, 'error': str(e)}
    
    async def test_rtsp_stream(self, rtsp_url: str, timeout: int = 10) -> Dict:
        """Test RTSP stream connectivity using OpenCV"""
        try:
            def test_stream():
                cap = cv2.VideoCapture(rtsp_url)
                cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
                cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
                cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
                
                if cap.isOpened():
                    ret, frame = cap.read()
                    cap.release()
                    if ret and frame is not None:
                        return {
                            'success': True,
                            'resolution': f"{frame.shape[1]}x{frame.shape[0]}",
                            'channels': frame.shape[2] if len(frame.shape) > 2 else 1
                        }
                cap.release()
                return {'success': False, 'error': 'Failed to read frame'}
            
            # Run in thread to avoid blocking
            loop = asyncio.get_event_loop()
            result = await asyncio.wait_for(
                loop.run_in_executor(None, test_stream), 
                timeout=timeout
            )
            return result
            
        except asyncio.TimeoutError:
            return {'success': False, 'error': 'Connection timeout'}
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    async def start_hls_stream(self, camera_id: str, rtsp_url: str) -> Dict:
        """Start HLS streaming using FFmpeg"""
        try:
            output_dir = self.streams_dir / camera_id
            output_dir.mkdir(exist_ok=True)
            
            hls_playlist = output_dir / "stream.m3u8"
            
            # FFmpeg command for HLS streaming
            cmd = [
                'ffmpeg', '-y',
                '-rtsp_transport', 'tcp',
                '-i', rtsp_url,
                '-c:v', 'libx264',
                '-preset', 'ultrafast',
                '-tune', 'zerolatency',
                '-g', '30',
                '-sc_threshold', '0',
                '-c:a', 'aac',
                '-b:a', '128k',
                '-f', 'hls',
                '-hls_time', '2',
                '-hls_list_size', '3',
                '-hls_flags', 'delete_old_segments',
                '-hls_segment_filename', str(output_dir / 'segment_%03d.ts'),
                str(hls_playlist)
            ]
            
            # Start FFmpeg process
            process = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True
            )
            
            # Store process info
            self.active_streams[camera_id] = {
                'process': process,
                'rtsp_url': rtsp_url,
                'hls_path': str(hls_playlist),
                'output_dir': str(output_dir),
                'started_at': time.time()
            }
            
            # Wait a bit to check if process started successfully
            await asyncio.sleep(2)
            
            if process.poll() is None:
                return {
                    'success': True,
                    'hls_url': f"/streams/{camera_id}/stream.m3u8",
                    'process_id': process.pid
                }
            else:
                stdout, stderr = process.communicate()
                return {'success': False, 'error': f'FFmpeg failed: {stderr}'}
                
        except Exception as e:
            logger.error(f"HLS streaming error: {e}")
            return {'success': False, 'error': str(e)}
    
    async def stop_hls_stream(self, camera_id: str) -> Dict:
        """Stop HLS streaming for camera"""
        try:
            if camera_id in self.active_streams:
                stream_info = self.active_streams[camera_id]
                process = stream_info['process']
                
                if process.poll() is None:
                    process.terminate()
                    await asyncio.sleep(1)
                    if process.poll() is None:
                        process.kill()
                
                # Clean up files
                output_dir = Path(stream_info['output_dir'])
                if output_dir.exists():
                    for file in output_dir.glob('*'):
                        try:
                            file.unlink()
                        except:
                            pass
                
                del self.active_streams[camera_id]
                return {'success': True, 'message': 'Stream stopped'}
            else:
                return {'success': False, 'error': 'Stream not found'}
                
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    async def register_camera(self, request):
        """Register camera for public access"""
        try:
            data = await request.json()
            
            camera_id = data.get('camera_id')
            local_ip = data.get('local_ip')
            username = data.get('username', 'admin')
            password = data.get('password')
            rtsp_port = data.get('rtsp_port', 554)
            brand = data.get('brand', 'hikvision')
            
            if not all([camera_id, local_ip, password]):
                return web.json_response({
                    'success': False,
                    'error': 'Missing required fields: camera_id, local_ip, password'
                }, status=400)
            
            # Generate RTSP URLs
            rtsp_urls = self.generate_rtsp_urls(camera_id, local_ip, username, password, rtsp_port, brand)
            
            # Register with DDNS
            ddns_result = await self.register_camera_with_ddns(camera_id, local_ip)
            
            # Test RTSP connectivity
            test_url = rtsp_urls['main_local']
            stream_test = await self.test_rtsp_stream(test_url)
            
            # Store camera configuration
            self.cameras[camera_id] = {
                'camera_id': camera_id,
                'local_ip': local_ip,
                'username': username,
                'password': password,
                'rtsp_port': rtsp_port,
                'brand': brand,
                'rtsp_urls': rtsp_urls,
                'ddns_result': ddns_result,
                'stream_test': stream_test,
                'registered_at': time.time()
            }
            
            return web.json_response({
                'success': True,
                'camera_id': camera_id,
                'public_domain': ddns_result.get('domain') if ddns_result['success'] else None,
                'rtsp_urls': rtsp_urls,
                'stream_test': stream_test,
                'ddns_registration': ddns_result,
                'access_instructions': self.generate_access_instructions(camera_id, rtsp_urls)
            })
            
        except Exception as e:
            logger.error(f"Camera registration error: {e}")
            return web.json_response({
                'success': False,
                'error': str(e)
            }, status=500)
    
    def generate_access_instructions(self, camera_id: str, rtsp_urls: Dict) -> Dict:
        """Generate access instructions for different platforms"""
        main_rtsp = rtsp_urls['main_stream']
        
        return {
            'vlc_instructions': {
                'description': 'Open VLC Media Player, go to Media > Open Network Stream',
                'url': main_rtsp,
                'steps': [
                    'Open VLC Media Player',
                    'Click Media menu',
                    'Select "Open Network Stream"',
                    f'Enter URL: {main_rtsp}',
                    'Click Play'
                ]
            },
            'ffmpeg_commands': {
                'view': f'ffplay "{main_rtsp}"',
                'record': f'ffmpeg -i "{main_rtsp}" -c copy recording.mp4',
                'stream_info': f'ffprobe "{main_rtsp}"'
            },
            'mobile_apps': {
                'android': [
                    'VLC for Android - Enter RTSP URL',
                    'IP Cam Viewer - Add camera with RTSP URL',
                    'tinyCam Monitor - Configure with RTSP URL'
                ],
                'ios': [
                    'VLC for iOS - Enter RTSP URL',
                    'Live Cams Pro - Add RTSP stream',
                    'RTSP Player - Direct RTSP playback'
                ]
            },
            'web_browser': {
                'url': f"https://cameras.csense.airivu.in/player/{camera_id}",
                'description': 'Access camera through web browser (requires HLS streaming)'
            }
        }
    
    async def get_camera_info(self, request):
        """Get camera information and status"""
        camera_id = request.match_info['camera_id']
        
        if camera_id not in self.cameras:
            return web.json_response({
                'success': False,
                'error': 'Camera not found'
            }, status=404)
        
        camera_info = self.cameras[camera_id]
        
        # Check if HLS stream is active
        hls_active = camera_id in self.active_streams
        
        return web.json_response({
            'success': True,
            'camera_id': camera_id,
            'local_ip': camera_info['local_ip'],
            'brand': camera_info['brand'],
            'public_domain': camera_info['ddns_result'].get('domain'),
            'rtsp_urls': camera_info['rtsp_urls'],
            'status': {
                'registered': True,
                'hls_streaming': hls_active,
                'last_test': camera_info['stream_test']
            },
            'access_instructions': self.generate_access_instructions(camera_id, camera_info['rtsp_urls'])
        })
    
    async def list_cameras(self, request):
        """List all registered cameras"""
        cameras_list = []
        
        for camera_id, camera_info in self.cameras.items():
            cameras_list.append({
                'camera_id': camera_id,
                'local_ip': camera_info['local_ip'],
                'brand': camera_info['brand'],
                'public_domain': camera_info['ddns_result'].get('domain'),
                'registered_at': camera_info['registered_at'],
                'status': {
                    'hls_streaming': camera_id in self.active_streams,
                    'ddns_registered': camera_info['ddns_result']['success'],
                    'last_stream_test': camera_info['stream_test']['success']
                }
            })
        
        return web.json_response({
            'success': True,
            'cameras': cameras_list,
            'count': len(cameras_list)
        })
    
    async def test_camera_stream(self, request):
        """Test camera RTSP stream"""
        camera_id = request.match_info['camera_id']
        username = request.query.get('username')
        password = request.query.get('password')
        
        if camera_id not in self.cameras:
            return web.json_response({
                'success': False,
                'error': 'Camera not found'
            }, status=404)
        
        camera_info = self.cameras[camera_id]
        
        # Use provided credentials or stored ones
        test_username = username or camera_info['username']
        test_password = password or camera_info['password']
        
        # Update RTSP URL with test credentials
        rtsp_url = f"rtsp://{test_username}:{test_password}@{camera_info['local_ip']}:{camera_info['rtsp_port']}/Streaming/Channels/101"
        
        stream_test = await self.test_rtsp_stream(rtsp_url)
        
        return web.json_response({
            'success': True,
            'camera_id': camera_id,
            'stream_test': stream_test,
            'tested_url': rtsp_url.replace(test_password, '***')  # Hide password in response
        })
    
    async def start_camera_hls(self, request):
        """Start HLS streaming for camera"""
        camera_id = request.match_info['camera_id']
        username = request.query.get('username')
        password = request.query.get('password')
        
        if camera_id not in self.cameras:
            return web.json_response({
                'success': False,
                'error': 'Camera not found'
            }, status=404)
        
        camera_info = self.cameras[camera_id]
        
        # Use provided credentials or stored ones
        stream_username = username or camera_info['username']
        stream_password = password or camera_info['password']
        
        rtsp_url = f"rtsp://{stream_username}:{stream_password}@{camera_info['local_ip']}:{camera_info['rtsp_port']}/Streaming/Channels/101"
        
        result = await self.start_hls_stream(camera_id, rtsp_url)
        
        return web.json_response(result)
    
    async def stop_camera_hls(self, request):
        """Stop HLS streaming for camera"""
        camera_id = request.match_info['camera_id']
        
        result = await self.stop_hls_stream(camera_id)
        return web.json_response(result)
    
    async def get_health(self, request):
        """Health check endpoint"""
        return web.json_response({
            'status': 'healthy',
            'service': 'RTSP Proxy Manager',
            'version': '1.0.0',
            'cameras_registered': len(self.cameras),
            'active_streams': len(self.active_streams),
            'timestamp': time.time()
        })
    
    async def serve_stream_file(self, request):
        """Serve HLS stream files"""
        camera_id = request.match_info['camera_id']
        filename = request.match_info['filename']
        
        file_path = self.streams_dir / camera_id / filename
        
        if not file_path.exists():
            return web.Response(status=404, text="Stream file not found")
        
        # Set appropriate headers for HLS
        headers = {
            'Access-Control-Allow-Origin': '*',
            'Cache-Control': 'no-cache'
        }
        
        if filename.endswith('.m3u8'):
            headers['Content-Type'] = 'application/vnd.apple.mpegurl'
        elif filename.endswith('.ts'):
            headers['Content-Type'] = 'video/MP2T'
        
        return web.FileResponse(file_path, headers=headers)
    
    def create_app(self):
        """Create aiohttp application"""
        app = web.Application()
        
        # API routes
        app.router.add_post('/api/camera/register', self.register_camera)
        app.router.add_get('/api/camera/{camera_id}', self.get_camera_info)
        app.router.add_get('/api/cameras', self.list_cameras)
        app.router.add_get('/api/camera/{camera_id}/test', self.test_camera_stream)
        app.router.add_post('/api/camera/{camera_id}/start-hls', self.start_camera_hls)
        app.router.add_post('/api/camera/{camera_id}/stop-hls', self.stop_camera_hls)
        app.router.add_get('/api/health', self.get_health)
        
        # Stream file serving
        app.router.add_get('/streams/{camera_id}/{filename}', self.serve_stream_file)
        
        # Static file serving for web interface
        app.router.add_static('/', path='public_camera_access/', name='static')
        
        # CORS middleware
        from aiohttp_cors import setup, ResourceOptions
        cors = setup(app, defaults={
            "*": ResourceOptions(
                allow_credentials=True,
                expose_headers="*",
                allow_headers="*",
                allow_methods="*"
            )
        })
        
        # Add CORS to all routes
        for route in list(app.router.routes()):
            cors.add(route)
        
        return app

async def main():
    """Main function to run the RTSP proxy server"""
    manager = RTSPProxyManager()
    app = manager.create_app()
    
    runner = web.AppRunner(app)
    await runner.setup()
    
    site = web.TCPSite(runner, '0.0.0.0', manager.port)
    await site.start()
    
    logger.info(f"🚀 RTSP Proxy Manager started on port {manager.port}")
    logger.info(f"📡 API available at http://localhost:{manager.port}/api")
    logger.info(f"🌐 Web interface at http://localhost:{manager.port}")
    
    try:
        await asyncio.Future()  # Run forever
    except KeyboardInterrupt:
        logger.info("Shutting down RTSP Proxy Manager...")
    finally:
        await runner.cleanup()

if __name__ == "__main__":
    asyncio.run(main())
