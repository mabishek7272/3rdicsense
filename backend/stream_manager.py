
import asyncio
import time
from typing import Dict, List, Any

import os
import cv2
import numpy as np

class StreamManager:
    def __init__(self):
        self.active_streams: Dict[str, Dict[str, Any]] = {}
        self.stream_viewers: Dict[str, List[Any]] = {}
        self.stream_timeouts: Dict[str, asyncio.Task] = {}

    async def start_stream(self, camera_id: str, rtsp_url: str):
        """Starts a new stream if it's not already running."""
        if camera_id not in self.active_streams:
            print(f"Starting stream for camera {camera_id}")
            process = await asyncio.create_subprocess_exec(
                'ffmpeg', '-i', rtsp_url, '-f', 'image2pipe', '-vcodec', 'mjpeg', '-',
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            self.active_streams[camera_id] = {
                "rtsp_url": rtsp_url,
                "start_time": time.time(),
                "process": process,
                "task": asyncio.create_task(self._stream_loop(camera_id, process))
            }
            self.stream_viewers[camera_id] = []
            self._schedule_timeout(camera_id)

    async def stop_stream(self, camera_id: str):
        """Stops a stream if it's running."""
        if camera_id in self.active_streams:
            print(f"Stopping stream for camera {camera_id}")
            
            # Cancel the streaming task
            task = self.active_streams[camera_id]["task"]
            if not task.done():
                task.cancel()
                try:
                    await task
                except asyncio.CancelledError:
                    print(f"✅ Stream task cancelled for camera {camera_id}")
            
            # Terminate the process
            process = self.active_streams[camera_id]["process"]
            if process and process.returncode is None:
                try:
                    process.terminate()
                    await process.wait()
                    print(f"✅ Process terminated for camera {camera_id}")
                except Exception as e:
                    print(f"⚠️ Error terminating process for camera {camera_id}: {e}")
            
            # Clean up
            del self.active_streams[camera_id]
            if camera_id in self.stream_viewers:
                del self.stream_viewers[camera_id]
            if camera_id in self.stream_timeouts:
                self.stream_timeouts[camera_id].cancel()
                del self.stream_timeouts[camera_id]
            
            print(f"✅ Stream cleanup completed for camera {camera_id}")

    async def add_viewer(self, camera_id: str, websocket: Any):
        """Adds a viewer to a stream."""
        if camera_id in self.stream_viewers:
            self.stream_viewers[camera_id].append(websocket)
            if camera_id in self.stream_timeouts:
                self.stream_timeouts[camera_id].cancel()
                del self.stream_timeouts[camera_id]

    async def remove_viewer(self, camera_id: str, websocket: Any):
        """Removes a viewer from a stream."""
        if camera_id in self.stream_viewers and websocket in self.stream_viewers[camera_id]:
            self.stream_viewers[camera_id].remove(websocket)
            if not self.stream_viewers[camera_id]:
                self._schedule_timeout(camera_id)

    def _schedule_timeout(self, camera_id: str):
        """Schedules a task to stop the stream after a timeout."""
        if camera_id in self.active_streams:
            print(f"Scheduling 15-second timeout for stream {camera_id}")
            self.stream_timeouts[camera_id] = asyncio.create_task(self._timeout_handler(camera_id))

    async def _timeout_handler(self, camera_id: str):
        """Stops a stream after a 15-second timeout."""
        try:
            await asyncio.sleep(15)
            if camera_id in self.active_streams and not self.stream_viewers.get(camera_id):
                print(f"Stream {camera_id} timed out after 15 seconds of inactivity.")
                await self.stop_stream(camera_id)
        except asyncio.CancelledError:
            print(f"Timeout handler cancelled for camera {camera_id}")
        except Exception as e:
            print(f"Error in timeout handler for camera {camera_id}: {e}")

    async def _stream_loop(self, camera_id: str, process: asyncio.subprocess.Process):
        """Reads frames from ffmpeg and sends them to viewers."""
        try:
            while True:
                try:
                    buffer = await process.stdout.readuntil(b'\xff\xd9')
                    if camera_id in self.stream_viewers:
                        for websocket in self.stream_viewers[camera_id]:
                            await websocket.send_bytes(buffer)
                except asyncio.CancelledError:
                    print(f"🛑 Stream loop cancelled for camera {camera_id}")
                    break
                except Exception as e:
                    print(f"Error in stream loop for camera {camera_id}: {e}")
                    break
        finally:
            # Ensure process is terminated
            if process and process.returncode is None:
                try:
                    process.terminate()
                    await process.wait()
                    print(f"✅ Process terminated for camera {camera_id}")
                except Exception as e:
                    print(f"⚠️ Error terminating process for camera {camera_id}: {e}")

# Global instance of the StreamManager
stream_manager = StreamManager()
