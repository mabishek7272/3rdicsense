"""
Enhanced Camera Discovery with Robust Testing for All Camera Providers
"""
import asyncio
import socket
import subprocess
import ipaddress
import cv2
import requests
import urllib.request
import urllib.error
import base64
from typing import List, Dict, Optional
import json
from datetime import datetime

class EnhancedCameraDiscovery:
    def __init__(self):
        self.common_rtsp_ports = [554, 8080, 8554, 1935, 8000, 8888]
        self.common_http_ports = [80, 8080, 8081, 8000, 8888, 9000]
        
        # Camera brand specific patterns
        self.brand_patterns = {
            "hikvision": {
                "ports": [8000, 80, 8080],
                "rtsp_patterns": ["/Streaming/Channels/101", "/Streaming/Channels/201", "/h264/ch1/main/av_stream"],
                "http_patterns": ["/ISAPI/Streaming/channels/101/picture", "/onvif-http/snapshot"]
            },
            "dahua": {
                "ports": [554, 80, 8080],
                "rtsp_patterns": ["/cam/realmonitor?channel=1&subtype=0", "/cam/realmonitor?channel=1&subtype=1"],
                "http_patterns": ["/cgi-bin/snapshot.cgi"]
            },
            "axis": {
                "ports": [554, 80, 8080],
                "rtsp_patterns": ["/axis-media/media.amp", "/onvif-media/media.amp"],
                "http_patterns": ["/axis-cgi/jpg/image.cgi"]
            },
            "foscam": {
                "ports": [554, 88, 8080],
                "rtsp_patterns": ["/videoMain", "/videoSub"],
                "http_patterns": ["/cgi-bin/CGIProxy.fcgi?cmd=snapPicture2"]
            },
            "generic": {
                "ports": [554, 8080, 8554],
                "rtsp_patterns": ["/stream1", "/h264_ulaw.sdp", "/video", "/live"],
                "http_patterns": ["/video", "/mjpeg", "/stream", "/live"]
            }
        }

    async def discover_network_cameras(self, network_range: str) -> List[Dict]:
        """Discover cameras on network with comprehensive testing"""
        discovered_cameras = []
        
        try:
            if '/' not in network_range:
                # Single IP
                hosts_to_scan = [ipaddress.IPv4Address(network_range)]
            else:
                network = ipaddress.IPv4Network(network_range, strict=False)
                hosts_to_scan = list(network.hosts())[:100]  # Limit for performance
            
            print(f"Scanning {len(hosts_to_scan)} IP addresses...")
            
            # Use asyncio for concurrent scanning
            tasks = []
            for ip in hosts_to_scan:
                tasks.append(self._scan_ip_for_cameras(str(ip)))
            
            results = await asyncio.gather(*tasks, return_exceptions=True)
            
            for result in results:
                if isinstance(result, list):
                    discovered_cameras.extend(result)
                    
        except Exception as e:
            print(f"Discovery error: {e}")
            
        return discovered_cameras

    async def _scan_ip_for_cameras(self, ip: str) -> List[Dict]:
        """Scan single IP for cameras"""
        cameras = []
        
        # Test RTSP ports
        for port in self.common_rtsp_ports:
            if await self._test_port_open(ip, port):
                # Test different brand patterns
                for brand, config in self.brand_patterns.items():
                    if port in config["ports"]:
                        for pattern in config["rtsp_patterns"]:
                            camera_info = await self._test_rtsp_camera(ip, port, pattern, brand)
                            if camera_info:
                                cameras.append(camera_info)
                                break
                        if cameras:  # Found camera for this brand
                            break
        
        # Test HTTP ports
        for port in self.common_http_ports:
            if await self._test_port_open(ip, port):
                camera_info = await self._test_http_camera(ip, port)
                if camera_info:
                    cameras.append(camera_info)
        
        return cameras

    async def _test_port_open(self, ip: str, port: int) -> bool:
        """Test if port is open"""
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(2)
            result = sock.connect_ex((ip, port))
            sock.close()
            return result == 0
        except:
            return False

    async def _test_rtsp_camera(self, ip: str, port: int, pattern: str, brand: str) -> Optional[Dict]:
        """Test RTSP camera with specific pattern"""
        try:
            rtsp_url = f"rtsp://{ip}:{port}{pattern}"
            
            # Test with OpenCV
            cap = cv2.VideoCapture(rtsp_url)
            cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
            ret, frame = cap.read()
            cap.release()
            
            if ret and frame is not None:
                return {
                    "ip": ip,
                    "port": port,
                    "type": "rtsp",
                    "brand": brand.title(),
                    "model": f"{brand.title()} Camera",
                    "rtsp_pattern": pattern,
                    "rtsp_url": rtsp_url,
                    "requires_auth": False,
                    "connection_status": "online"
                }
            else:
                # Test if it requires auth
                auth_required = await self._test_rtsp_auth_required(ip, port, pattern)
                if auth_required:
                    return {
                        "ip": ip,
                        "port": port,
                        "type": "rtsp",
                        "brand": brand.title(),
                        "model": f"{brand.title()} Camera",
                        "rtsp_pattern": pattern,
                        "rtsp_url": rtsp_url,
                        "requires_auth": True,
                        "connection_status": "auth_required"
                    }
        except Exception as e:
            print(f"RTSP test error for {ip}:{port}{pattern}: {e}")
        
        return None

    async def _test_http_camera(self, ip: str, port: int) -> Optional[Dict]:
        """Test HTTP camera"""
        try:
            # Test common HTTP paths
            paths = ["/video", "/mjpeg", "/stream", "/live", "/", "/cgi-bin/snapshot.cgi"]
            
            for path in paths:
                try:
                    url = f"http://{ip}:{port}{path}"
                    req = urllib.request.Request(url)
                    req.add_header('User-Agent', 'Mozilla/5.0')
                    
                    with urllib.request.urlopen(req, timeout=3) as response:
                        if response.status == 200:
                            content_type = response.headers.get('Content-Type', '').lower()
                            if any(ct in content_type for ct in ['video', 'image', 'mjpeg', 'multipart']):
                                return {
                                    "ip": ip,
                                    "port": port,
                                    "type": "http",
                                    "brand": "Generic",
                                    "model": "HTTP Camera",
                                    "http_path": path,
                                    "http_url": url,
                                    "requires_auth": False,
                                    "connection_status": "online"
                                }
                except urllib.error.HTTPError as e:
                    if e.code == 401:  # Auth required
                        return {
                            "ip": ip,
                            "port": port,
                            "type": "http",
                            "brand": "Generic",
                            "model": "HTTP Camera",
                            "http_path": path,
                            "http_url": f"http://{ip}:{port}{path}",
                            "requires_auth": True,
                            "connection_status": "auth_required"
                        }
                except:
                    continue
        except Exception as e:
            print(f"HTTP test error for {ip}:{port}: {e}")
        
        return None

    async def _test_rtsp_auth_required(self, ip: str, port: int, pattern: str) -> bool:
        """Test if RTSP camera requires authentication"""
        try:
            # Send RTSP DESCRIBE request
            rtsp_request = f"DESCRIBE rtsp://{ip}:{port}{pattern} RTSP/1.0\r\nCSeq: 1\r\nUser-Agent: CameraDiscovery\r\n\r\n"
            
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(3)
            sock.connect((ip, port))
            sock.send(rtsp_request.encode())
            
            response = sock.recv(1024).decode()
            sock.close()
            
            return "401" in response or "Unauthorized" in response
        except:
            return True  # Assume auth required if test fails

    async def test_camera_connection(self, camera_data: Dict) -> bool:
        """Test camera connection with provided credentials"""
        try:
            if camera_data.get("type") == "rtsp":
                return await self._test_rtsp_with_auth(camera_data)
            elif camera_data.get("type") == "http":
                return await self._test_http_with_auth(camera_data)
            else:
                # Auto-detect type
                if camera_data.get("port", 554) in self.common_rtsp_ports:
                    return await self._test_rtsp_with_auth(camera_data)
                else:
                    return await self._test_http_with_auth(camera_data)
        except Exception as e:
            print(f"Connection test error: {e}")
            return False

    async def _test_rtsp_with_auth(self, camera_data: Dict) -> bool:
        """Test RTSP camera with authentication"""
        try:
            ip = camera_data["ip"]
            port = camera_data.get("port", 554)
            pattern = camera_data.get("rtsp_pattern", "/stream1")
            username = camera_data.get("username", "")
            password = camera_data.get("password", "")
            
            if username and password:
                rtsp_url = f"rtsp://{username}:{password}@{ip}:{port}{pattern}"
            else:
                rtsp_url = f"rtsp://{ip}:{port}{pattern}"
            
            cap = cv2.VideoCapture(rtsp_url)
            cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
            ret, frame = cap.read()
            cap.release()
            
            return ret and frame is not None
        except:
            return False

    async def _test_http_with_auth(self, camera_data: Dict) -> bool:
        """Test HTTP camera with authentication"""
        try:
            ip = camera_data["ip"]
            port = camera_data.get("port", 80)
            path = camera_data.get("http_path", "/video")
            username = camera_data.get("username", "")
            password = camera_data.get("password", "")
            
            url = f"http://{ip}:{port}{path}"
            req = urllib.request.Request(url)
            req.add_header('User-Agent', 'Mozilla/5.0')
            
            if username and password:
                credentials = base64.b64encode(f"{username}:{password}".encode()).decode()
                req.add_header('Authorization', f'Basic {credentials}')
            
            with urllib.request.urlopen(req, timeout=3) as response:
                return response.status == 200
        except:
            return False

    async def detect_auth_requirement(self, camera_data: Dict) -> bool:
        """Detect if camera requires authentication"""
        try:
            if camera_data.get("type") == "rtsp":
                return await self._test_rtsp_auth_required(
                    camera_data["ip"], 
                    camera_data.get("port", 554), 
                    camera_data.get("rtsp_pattern", "/stream1")
                )
            else:
                # For HTTP, try without auth first
                test_result = await self._test_http_with_auth({
                    "ip": camera_data["ip"],
                    "port": camera_data.get("port", 80),
                    "http_path": camera_data.get("http_path", "/video")
                })
                return not test_result
        except:
            return True

    def get_mac_address(self, ip: str) -> Optional[str]:
        """Get MAC address for IP using ARP"""
        try:
            result = subprocess.run(["arp", "-a"], capture_output=True, text=True, timeout=5)
            if result.returncode == 0:
                for line in result.stdout.split('\n'):
                    if ip in line:
                        parts = line.strip().split()
                        for part in parts:
                            if '-' in part and len(part) == 17:
                                return part.replace('-', ':')
        except:
            pass
        return None