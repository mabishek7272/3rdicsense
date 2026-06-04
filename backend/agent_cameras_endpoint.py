# Add this to main.py

@app.get("/api/cameras/agent-cameras")
async def get_agent_cameras():
    """Get cameras from connected agents with latest frames"""
    cameras = []
    
    for agent_id, agent_info in agent_status.items():
        if agent_info.get('cameras'):
            for camera_id in agent_info['cameras']:
                latest_frames = agent_info.get('latest_frames', {})
                camera_frame = latest_frames.get(camera_id, {})
                
                cameras.append({
                    "id": f"{agent_id}_{camera_id}",
                    "name": camera_id,
                    "agentId": agent_id,
                    "agentName": agent_id.replace('agent_', 'Agent '),
                    "status": "active" if camera_frame.get('data') else "inactive",
                    "lastFrame": camera_frame.get('timestamp'),
                    "frameCount": agent_info.get('frames_received', 0),
                    "lastSnapshot": camera_frame.get('data')  # base64 JPEG
                })
    
    return {"cameras": cameras}