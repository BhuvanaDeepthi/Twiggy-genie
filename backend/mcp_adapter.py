from mcp.server.fastmcp import FastMCP
from .tools import TOOLS

mcp = FastMCP('Twiggy Genie', streamable_http_path='/mcp', stateless_http=True, json_response=True)
for operation in TOOLS.values():
    mcp.tool()(operation)
