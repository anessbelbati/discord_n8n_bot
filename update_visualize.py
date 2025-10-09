"""
Script to update n8n_setup.py with the new visualize implementation
"""

# Read the file
with open('cogs/n8n_setup.py', 'r', encoding='utf-8') as f:
    lines = f.readlines()

# Find the visualize_workflow_slash function
visualize_start = None
visualize_end = None

for i, line in enumerate(lines):
    if 'async def visualize_workflow_slash(' in line:
        visualize_start = i
    if visualize_start and line.strip() == '' and i > visualize_start + 100:
        # Look for the next function definition
        if 'def _build_workflow_visualization(' in lines[i+1]:
            visualize_end = i
            break

print(f"Found visualize_workflow_slash at line {visualize_start}")
print(f"Function ends around line {visualize_end}")

# Now let's find _build_workflow_visualization
build_viz_start = None
build_viz_end = None

for i, line in enumerate(lines):
    if 'def _build_workflow_visualization(' in line:
        build_viz_start = i
        # Find end - look for next method definition
        for j in range(i+1, len(lines)):
            if lines[j].startswith('    def ') and j > i + 10:
                build_viz_end = j
                break

print(f"Found _build_workflow_visualization at line {build_viz_start}")
print(f"Function ends around line {build_viz_end}")

# Show what we're going to replace
if visualize_start and visualize_end:
    print("\n=== visualize_workflow_slash function ===")
    print(f"Lines {visualize_start} to {visualize_end}")
    print("First few lines:")
    print(''.join(lines[visualize_start:visualize_start+10]))

if build_viz_start and build_viz_end:
    print("\n=== _build_workflow_visualization function ===")
    print(f"Lines {build_viz_start} to {build_viz_end}")
    print("First few lines:")
    print(''.join(lines[build_viz_start:build_viz_start+10]))
