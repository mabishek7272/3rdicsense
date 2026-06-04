# Add this to main.py to fix agent download

@app.get("/api/agent/download/{platform}")
async def download_agent_by_platform(platform: str):
    """Download agent binary with GUI support for specific platform"""
    platform_files = {
        "windows": "enhanced_agent_gui_updated.py",  # Python GUI for Windows
        "macos": "csense-agent-macos",
        "linux": "csense-agent-linux"
    }
    
    if platform not in platform_files:
        raise HTTPException(status_code=400, detail="Unsupported platform")
    
    filename = platform_files[platform]
    
    # Try multiple possible locations
    possible_paths = [
        f"../CsenseAgent/{filename}",
        f"./CsenseAgent/{filename}",
        f"./{filename}",
        f"CsenseAgent/{filename}"
    ]
    
    for agent_path in possible_paths:
        if os.path.exists(agent_path):
            # For Windows, serve the Python GUI with proper filename
            if platform == "windows":
                return FileResponse(
                    agent_path,
                    media_type="text/plain",
                    filename="csense-agent-gui.py"  # Serve as .py file
                )
            else:
                return FileResponse(
                    agent_path,
                    media_type="application/octet-stream",
                    filename=filename
                )
    
    raise HTTPException(
        status_code=404, 
        detail=f"Agent binary for {platform} not available. The Python GUI is ready to use."
    )

@app.get("/csense-agent-gui.exe")
async def download_gui_agent():
    """Download the GUI version of the agent - serves Python file"""
    gui_path = "../CsenseAgent/enhanced_agent_gui_updated.py"
    
    if os.path.exists(gui_path):
        return FileResponse(
            gui_path,
            media_type="text/plain",
            filename="csense-agent-gui.py"
        )
    else:
        raise HTTPException(
            status_code=404,
            detail="GUI agent not found."
        )