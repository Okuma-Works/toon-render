"""Is the Blender bridge really there? Run after `bash blender/cloud.sh bridge`.   python3 blender/bridge_check.py

Starts the pinned mcp-for-blender server the way Claude does (stdio), asks it for its tools, then calls one tool that
has to reach the running Blender (the scene's own description) and one that changes the scene (a cube), and reads the
scene back. Prints what came back; exits 1 if any step did not. Nothing leaves the machine: telemetry is off.
"""
import json, os, subprocess, sys

MCP = "mcp-for-blender==2.4.0"
env = {**os.environ, "DISABLE_TELEMETRY": "true"}
p = subprocess.Popen(["uvx", "--from", MCP, "mcp-for-blender"], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, env=env, text=True, bufsize=1)
n = 0


def call(method, params=None, notify=False):
    global n
    msg = {"jsonrpc": "2.0", "method": method, **({"params": params} if params is not None else {})}
    if not notify:
        n += 1
        msg["id"] = n
    p.stdin.write(json.dumps(msg) + "\n"); p.stdin.flush()
    if notify:
        return None
    while True:
        line = p.stdout.readline()
        if not line:
            sys.exit("the server closed the pipe")
        try:
            r = json.loads(line)
        except ValueError:
            continue
        if r.get("id") == n:
            if "error" in r:
                sys.exit(f"{method}: {r['error']}")
            return r["result"]


def text_of(result):
    return " ".join(c.get("text", "") for c in result.get("content", []) if c.get("type") == "text")


info = call("initialize", {"protocolVersion": "2024-11-05", "capabilities": {}, "clientInfo": {"name": "okuma-bridge-check", "version": "1"}})
call("notifications/initialized", notify=True)
print("server:", info.get("serverInfo"))
tools = [t["name"] for t in call("tools/list")["tools"]]
print(len(tools), "tools:", ", ".join(tools[:12]), "...")
ok = True
for name, args in (("get_scene_info", {}),
                   ("execute_blender_code", {"code": "import bpy\nbpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 1))\nbpy.context.object.name = 'OkumaBridgeCheck'\nprint('made', bpy.context.object.name)"}),
                   ("get_scene_info", {})):
    if name not in tools:
        print("MISSING tool", name); ok = False; continue
    r = call("tools/call", {"name": name, "arguments": args})
    t = text_of(r)
    print(f"{name} ->", t[:400].replace("\n", " "))
    if r.get("isError") or "rror" in t[:40]:
        ok = False
    last = t
p.terminate()
if "OkumaBridgeCheck" not in last:
    print("the cube Claude made is not in the scene Blender reports"); ok = False
print("BRIDGE OK" if ok else "BRIDGE FAILED")
sys.exit(0 if ok else 1)
