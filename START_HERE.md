# Start here

New to Blender and modding? Follow the step-by-step beginner guide:
https://claude.ai/artifact/7zx9gUemw85URh3vGGX3KP

Short version:
0. Cloned from GitHub? First run  python tools\make_tga.py  (rebuilds the .tga textures, which aren't stored in git).
1. Install Blender **4.5 LTS** (not 5.x) plus SCS Blender Tools **Update (v7)** for Blender 4.5:
   https://github.com/Michaleczeq/BlenderTools/releases/v2.4.1.7  (v8/v9 are for Blender 5.0+)
2. Build the bus:  "C:\Program Files\Blender Foundation\Blender 4.5\blender.exe" -b -P blender\build_bus_body.py -- --blend blender\bus_body.blend
3. Pull your game data:  python tools\pull_vanilla.py --base C:\Modding\extracted --donor renault.t
4. Make it game-ready in Blender (README, Step 4), then test in ETS2 1.62.
