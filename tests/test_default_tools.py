
from backend.app.tools.default_tools import create_default_registry

registry = create_default_registry()

print("FORGEAI REGISTERED TOOLS")
print("=" * 40)

for tool in registry.list_tools():
    print("-", tool["name"], ":", tool["description"])
