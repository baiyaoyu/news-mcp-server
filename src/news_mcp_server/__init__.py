from news_mcp_server.server import server
import os
import sys

def run():
    """Initialize and run the MCP server."""
    print("Starting News Papaer MCP server...")
    print("This Server Will Get News from thePaper And Zaobao(SG)")
    server.run(transport="sse",host="0.0.0.0",port=8088)
    

def main():
    run()
