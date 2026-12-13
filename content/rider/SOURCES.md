# Road rider

[road_rider.py](../../tools/assets/road_rider.py) generates the original cycling kit, articulated body and road bicycle in Blender. The owner’s supplied ride screenshots informed the scale of the rider in the chase view, the forward lean and visibility of kit panels. All meshes, equipment, colours and garment details were designed for OpenBike. No game assets or textures were extracted.

The assembled GLB uses metres, with its origin on the road under the bottom bracket. In Blender the rider faces +Y, which becomes −Z in Godot. The hubs turn about X, and the crank, thigh, shin and shoe each have their own joint origin on each side. The live pedal stroke uses the same spindle and knee positions as the exported pose at zero degrees.

Rebuild with `tools/assets/build_assets.py road_rider` using the worldbuild Python. Keep the names of the four materials and twelve nodes in sync with [RiderAvatar.cs](../../game/scripts/RiderAvatar.cs). The jersey and helmet can change colour independently for nearby riders. The bicycle and clothing retain their vertex colours. Distant pack members use the smaller rig baked by RiderPoses.
