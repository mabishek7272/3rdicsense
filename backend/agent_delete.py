# Simple agent delete endpoint
from fastapi import HTTPException, Request, Depends
from auth import get_current_active_user
from database import User

async def delete_agent_endpoint(request: Request, agent_id: str, current_user: User = Depends(get_current_active_user)):
    """Delete an agent with confirmation - requires typing agent ID in request body"""
    try:
        request_data = await request.json()
        confirmation_code = request_data.get("confirmation_code")
    except:
        raise HTTPException(status_code=400, detail="Request body with confirmation_code required")
    
    # Import globals from main
    from main import agent_status, connected_agents, agent_cameras
    
    # Check if agent belongs to current user
    if agent_id in agent_status:
        agent_info = agent_status[agent_id]
        if agent_info.get("user_email") != current_user.email:
            raise HTTPException(status_code=403, detail="You can only delete your own agents")
    
    # Verify confirmation code matches agent ID
    if confirmation_code != agent_id:
        raise HTTPException(status_code=400, detail="Confirmation code must match agent ID exactly")
    
    try:
        # Disconnect agent if still connected
        if agent_id in connected_agents:
            try:
                await connected_agents[agent_id].send_json({
                    "type": "shutdown",
                    "message": "Agent deleted by user"
                })
                await connected_agents[agent_id].close()
                del connected_agents[agent_id]
            except:
                pass
        
        # Remove from agent status
        if agent_id in agent_status:
            del agent_status[agent_id]
        
        # Remove agent cameras
        if agent_id in agent_cameras:
            del agent_cameras[agent_id]
        
        return {
            "status": "success", 
            "message": f"Agent {agent_id} and all its configurations have been permanently deleted"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to delete agent: {e}")