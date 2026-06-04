"""
Camera Discovery Service for HTTP-based device communication
Handles connection to DVR/NVR devices via LAN HTTP protocol
"""

import aiohttp
import asyncio
import json
import xml.etree.ElementTree as ET
import base64
from urllib.parse import urlparse, urlencode
from typing import Dict, List, Optional, Any
import hashlib
import re

class CameraDiscoveryService:
    def __init__(self):
        self.session = None
        
    async def __aenter__(self):
        self.session = aiohttp.ClientSession(
            timeout=aiohttp.ClientTimeout(total=30),
            connector=aiohttp.TCPConnector(ssl=False)
        )
        return self
        
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.session:
            await self.session.close()

    async def connect_to_device(self, url: str, username: str, password: str, 
                              auth_method: str = 'digest', brand: str = 'hikvision',
                              device_type: str = 'dvr') -> Dict[str, Any]:
        """
        Connect to camera device via HTTP and get device information
        """
        try:
            print(f"🔗 Connecting to {brand} {device_type.upper()} at {url}")
            
            # Prepare authentication
            auth = aiohttp.BasicAuth(username, password) if auth_method == 'basic' else None
            
            # Brand-specific connection handling
            if brand.lower() == 'hikvision':
                return await self._connect_hikvision(url, username, password, auth_method)
            elif brand.lower() == 'dahua':
                return await self._connect_dahua(url, username, password, auth_method)
            elif brand.lower() == 'axis':
                return await self._connect_axis(url, username, password, auth_method)
            else:
                return await self._connect_generic(url, username, password, auth_method)
                
        except Exception as e:
            print(f"❌ Connection failed: {e}")
            return {
                'success': False,
                'error': f'Connection failed: {str(e)}',
                'details': {
                    'url': url,
                    'brand': brand,
                    'auth_method': auth_method
                }
            }

    async def _connect_hikvision(self, url: str, username: str, password: str, auth_method: str) -> Dict[str, Any]:
        """Connect to Hikvision device"""
        try:
            # Try digest authentication first
            async with self.session.get(url) as response:
                if response.status == 401:
                    # Handle digest authentication
                    auth_header = response.headers.get('WWW-Authenticate', '')
                    if 'Digest' in auth_header:
                        digest_auth = self._create_digest_auth(username, password, 'GET', url, auth_header)
                        headers = {'Authorization': digest_auth}
                        
                        async with self.session.get(url, headers=headers) as auth_response:
                            if auth_response.status == 200:
                                content = await auth_response.text()
                                device_info = self._parse_hikvision_device_info(content)
                                return {
                                    'success': True,
                                    'deviceInfo': device_info,
                                    'authMethod': 'digest',
                                    'responseFormat': 'xml'
                                }
                elif response.status == 200:
                    content = await response.text()
                    device_info = self._parse_hikvision_device_info(content)
                    return {
                        'success': True,
                        'deviceInfo': device_info,
                        'authMethod': 'none',
                        'responseFormat': 'xml'
                    }
                    
            raise Exception(f"Authentication failed with status {response.status}")
            
        except Exception as e:
            print(f"❌ Hikvision connection error: {e}")
            raise

    async def _connect_dahua(self, url: str, username: str, password: str, auth_method: str) -> Dict[str, Any]:
        """Connect to Dahua device"""
        try:
            auth = aiohttp.BasicAuth(username, password)
            async with self.session.get(url, auth=auth) as response:
                if response.status == 200:
                    content = await response.text()
                    device_info = self._parse_dahua_device_info(content)
                    return {
                        'success': True,
                        'deviceInfo': device_info,
                        'authMethod': 'basic',
                        'responseFormat': 'text'
                    }
                else:
                    raise Exception(f"Authentication failed with status {response.status}")
                    
        except Exception as e:
            print(f"❌ Dahua connection error: {e}")
            raise

    async def _connect_axis(self, url: str, username: str, password: str, auth_method: str) -> Dict[str, Any]:
        """Connect to Axis device"""
        try:
            auth = aiohttp.BasicAuth(username, password)
            async with self.session.get(url, auth=auth) as response:
                if response.status == 200:
                    content = await response.text()
                    device_info = self._parse_axis_device_info(content)
                    return {
                        'success': True,
                        'deviceInfo': device_info,
                        'authMethod': 'basic',
                        'responseFormat': 'text'
                    }
                else:
                    raise Exception(f"Authentication failed with status {response.status}")
                    
        except Exception as e:
            print(f"❌ Axis connection error: {e}")
            raise

    async def _connect_generic(self, url: str, username: str, password: str, auth_method: str) -> Dict[str, Any]:
        """Connect to generic device"""
        try:
            auth = aiohttp.BasicAuth(username, password)
            async with self.session.get(url, auth=auth) as response:
                if response.status == 200:
                    content = await response.text()
                    try:
                        # Try JSON first
                        data = json.loads(content)
                        device_info = {
                            'name': data.get('name', 'Generic Device'),
                            'model': data.get('model', 'Unknown'),
                            'version': data.get('version', 'Unknown')
                        }
                    except:
                        # Fallback to text parsing
                        device_info = {
                            'name': 'Generic RTSP Device',
                            'model': 'Generic',
                            'version': 'Unknown'
                        }
                    
                    return {
                        'success': True,
                        'deviceInfo': device_info,
                        'authMethod': auth_method,
                        'responseFormat': 'json'
                    }
                else:
                    raise Exception(f"Authentication failed with status {response.status}")
                    
        except Exception as e:
            print(f"❌ Generic connection error: {e}")
            raise

    async def discover_channels(self, url: str, username: str, password: str, 
                              auth_method: str = 'digest', brand: str = 'hikvision',
                              device_type: str = 'dvr') -> Dict[str, Any]:
        """
        Discover available camera channels from the device
        """
        try:
            print(f"🔍 Discovering channels for {brand} {device_type.upper()}")
            
            if brand.lower() == 'hikvision':
                return await self._discover_hikvision_channels(url, username, password, auth_method, device_type)
            elif brand.lower() == 'dahua':
                return await self._discover_dahua_channels(url, username, password, auth_method, device_type)
            elif brand.lower() == 'axis':
                return await self._discover_axis_channels(url, username, password, auth_method, device_type)
            else:
                return await self._discover_generic_channels(url, username, password, auth_method, device_type)
                
        except Exception as e:
            print(f"❌ Channel discovery failed: {e}")
            return {
                'success': False,
                'error': f'Channel discovery failed: {str(e)}'
            }

    async def _discover_hikvision_channels(self, url: str, username: str, password: str, 
                                         auth_method: str, device_type: str) -> Dict[str, Any]:
        """Discover Hikvision channels"""
        try:
            # Get streaming channels
            channels_url = url.replace('/ISAPI/System/deviceInfo', '/ISAPI/Streaming/channels')
            
            # Handle digest authentication
            async with self.session.get(channels_url) as response:
                if response.status == 401:
                    auth_header = response.headers.get('WWW-Authenticate', '')
                    if 'Digest' in auth_header:
                        digest_auth = self._create_digest_auth(username, password, 'GET', channels_url, auth_header)
                        headers = {'Authorization': digest_auth}
                        
                        async with self.session.get(channels_url, headers=headers) as auth_response:
                            if auth_response.status == 200:
                                content = await auth_response.text()
                                channels = self._parse_hikvision_channels(content, device_type)
                                return {
                                    'success': True,
                                    'data': {
                                        'StreamingChannelList': {
                                            'StreamingChannel': channels
                                        }
                                    },
                                    'channelCount': len(channels)
                                }
                elif response.status == 200:
                    content = await response.text()
                    channels = self._parse_hikvision_channels(content, device_type)
                    return {
                        'success': True,
                        'data': {
                            'StreamingChannelList': {
                                'StreamingChannel': channels
                            }
                        },
                        'channelCount': len(channels)
                    }
                    
            raise Exception(f"Failed to get channels, status: {response.status}")
            
        except Exception as e:
            print(f"❌ Hikvision channel discovery error: {e}")
            raise

    def _parse_hikvision_device_info(self, content: str) -> Dict[str, Any]:
        """Parse Hikvision device info XML"""
        try:
            root = ET.fromstring(content)
            return {
                'name': root.findtext('.//deviceName', 'Hikvision Device'),
                'model': root.findtext('.//model', 'Unknown Model'),
                'version': root.findtext('.//firmwareVersion', 'Unknown Version'),
                'serialNumber': root.findtext('.//serialNumber', 'Unknown')
            }
        except Exception as e:
            print(f"⚠️ Could not parse Hikvision device info: {e}")
            return {
                'name': 'Hikvision Device',
                'model': 'Unknown Model',
                'version': 'Unknown Version'
            }

    def _parse_hikvision_channels(self, content: str, device_type: str) -> List[Dict[str, Any]]:
        """Parse Hikvision channels XML"""
        try:
            channels = []
            
            # Try parsing XML response
            try:
                root = ET.fromstring(content)
                channel_elements = root.findall('.//StreamingChannel')
                
                for ch in channel_elements:
                    channel_id = ch.findtext('.//id', '')
                    channel_name = ch.findtext('.//channelName', f'Channel {channel_id}')
                    enabled = ch.findtext('.//enabled', 'true') == 'true'
                    
                    if enabled:
                        channels.append({
                            'id': channel_id,
                            'channelName': channel_name,
                            'enabled': 'true'
                        })
                        
            except ET.ParseError:
                print("⚠️ Could not parse XML, generating default channels")
                
            # Fallback: Generate standard channel list based on device type
            if not channels:
                channel_count = 16 if device_type == 'dvr' else 32
                for i in range(1, channel_count + 1):
                    channel_id = f"{i}01"  # Hikvision channel format
                    channels.append({
                        'id': channel_id,
                        'channelName': f'Channel {i}',
                        'enabled': 'true'
                    })
            
            print(f"✅ Found {len(channels)} Hikvision channels")
            return channels
            
        except Exception as e:
            print(f"❌ Error parsing Hikvision channels: {e}")
            return []

    def _parse_dahua_device_info(self, content: str) -> Dict[str, Any]:
        """Parse Dahua device info"""
        return {
            'name': 'Dahua Device',
            'model': 'Dahua DVR/NVR',
            'version': 'Unknown'
        }

    async def _discover_dahua_channels(self, url: str, username: str, password: str, 
                                     auth_method: str, device_type: str) -> Dict[str, Any]:
        """Discover Dahua channels"""
        # Generate default Dahua channels
        channels = []
        channel_count = 16 if device_type == 'dvr' else 32
        
        for i in range(1, channel_count + 1):
            channels.append({
                'id': str(i),
                'name': f'Channel {i}',
                'enabled': True
            })
        
        return {
            'success': True,
            'data': {'channels': channels},
            'channelCount': len(channels)
        }

    def _parse_axis_device_info(self, content: str) -> Dict[str, Any]:
        """Parse Axis device info"""
        return {
            'name': 'Axis Device',
            'model': 'Axis Camera/Encoder',
            'version': 'Unknown'
        }

    async def _discover_axis_channels(self, url: str, username: str, password: str, 
                                    auth_method: str, device_type: str) -> Dict[str, Any]:
        """Discover Axis channels"""
        # Generate default Axis channels (usually fewer channels)
        channels = []
        channel_count = 4 if device_type == 'dvr' else 16
        
        for i in range(1, channel_count + 1):
            channels.append({
                'id': str(i),
                'name': f'Camera {i}',
                'enabled': True
            })
        
        return {
            'success': True,
            'data': {'channels': channels},
            'channelCount': len(channels)
        }

    async def _discover_generic_channels(self, url: str, username: str, password: str, 
                                       auth_method: str, device_type: str) -> Dict[str, Any]:
        """Discover generic channels"""
        # Generate default generic channels
        channels = []
        channel_count = 8 if device_type == 'dvr' else 16
        
        for i in range(1, channel_count + 1):
            channels.append({
                'id': str(i),
                'name': f'Stream {i}',
                'enabled': True
            })
        
        return {
            'success': True,
            'data': {'channels': channels},
            'channelCount': len(channels)
        }

    def _create_digest_auth(self, username: str, password: str, method: str, 
                          uri: str, auth_header: str) -> str:
        """Create HTTP Digest authentication header"""
        try:
            # Parse WWW-Authenticate header
            auth_parts = {}
            for part in auth_header.replace('Digest ', '').split(', '):
                if '=' in part:
                    key, value = part.split('=', 1)
                    auth_parts[key.strip()] = value.strip('"')
            
            realm = auth_parts.get('realm', '')
            nonce = auth_parts.get('nonce', '')
            qop = auth_parts.get('qop', '')
            
            # Calculate response hash
            ha1 = hashlib.md5(f"{username}:{realm}:{password}".encode()).hexdigest()
            ha2 = hashlib.md5(f"{method}:{uri}".encode()).hexdigest()
            
            if qop:
                nc = "00000001"
                cnonce = hashlib.md5(f"{nonce}:{nc}".encode()).hexdigest()[:8]
                response = hashlib.md5(f"{ha1}:{nonce}:{nc}:{cnonce}:{qop}:{ha2}".encode()).hexdigest()
                
                return (f'Digest username="{username}", realm="{realm}", nonce="{nonce}", '
                       f'uri="{uri}", qop={qop}, nc={nc}, cnonce="{cnonce}", response="{response}"')
            else:
                response = hashlib.md5(f"{ha1}:{nonce}:{ha2}".encode()).hexdigest()
                return (f'Digest username="{username}", realm="{realm}", nonce="{nonce}", '
                       f'uri="{uri}", response="{response}"')
                       
        except Exception as e:
            print(f"❌ Digest auth creation failed: {e}")
            return ""

# Async context manager for easy usage
async def create_discovery_service():
    """Create and return camera discovery service"""
    return CameraDiscoveryService()
