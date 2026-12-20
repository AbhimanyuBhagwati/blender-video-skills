# Blender 5 notes

Things that behaved differently from what the documentation or older examples suggest, each found the hard
way. Check here first when something renders black, a key does nothing, or Blender stops.

## Running

- Always `blender -b --factory-startup --python-exit-code 1 -P script.py -- args`: no window, none of the
  person's add-ons or preferences, and a Python error stops Blender with a failure code.
- `-P` does not put the script's folder on `sys.path`; scripts add it themselves.
- `from module import *` leaves out names that start with `_`.
- Blender can't be given Python attributes of your own on its data (`material.on = …` fails); name the node
  and find it again (`m.node_tree.nodes['on']`).
- Two Blenders rendering side by side (EEVEE or Workbench) are nearly twice as fast as one; Cycles on the GPU
  gains less, but two still overlap the scene loading of one with the rendering of the other.
- The first Cycles render on a Mac compiles its GPU kernels (a minute or more, once).

## Data and animation

- Materials and worlds always have node trees; don't set `use_nodes`.
- Keyframes live in layered actions: `action.layers[0].strips[0].channelbag(slot).fcurves`. To build curves
  directly: `act.slots.new(id_type='OBJECT', name=…)`, `act.layers.new('Layer').strips.new(type='KEYFRAME')`,
  `strip.channelbag(slot, ensure=True).fcurves.new(path, index=i)`.
- `keyframe_insert` works on node sockets too (`socket.keyframe_insert('default_value', frame=f)`); the keys
  belong to the material's node tree.
- An F-curve NOISE modifier makes a slow random drift (camera sway, flame flicker) without any keys.
- A light's power is `light_object.data.energy`, not the object's.

## Rendering

- Set `image_settings.media_type` ('IMAGE' or 'VIDEO') before `file_format`.
- `render.use_overwrite = False` skips frames that exist, which makes renders resumable; a stopped render can
  leave a half-written PNG, so check that each file ends with the IEND chunk and remove broken ones first.
- AgX is the default view; its looks are named like 'AgX - Medium High Contrast'. Flat pictures (interfaces,
  titles) want 'Standard', or their colours shift.
- Cycles: `use_animated_seed = True`, or the denoiser's leftovers stand still on the picture like dirt on a lens.
- The compositor is a node group: `scene.compositing_node_group = bpy.data.node_groups.new(…, 'CompositorNodeTree')`,
  with a `NodeGroupOutput` and an output socket made through `tree.interface.new_socket`.
- The denoising albedo (the surfaces' own colours, unlit) comes from `view_layer.cycles.denoising_store_passes`
  and a File Output node; that is the "colours" pass of a making-of shot.

## The video sequencer (if you edit in Blender)

- Build the edit in `bpy.context.scene`. In background mode only that scene's animation is evaluated, so fades
  in a new scene never move and `render(scene=…)` comes out black.
- After `strip.move_to_meta(meta)` set `meta.duration`; a new meta strip is one frame long.
- A missing image file in a strip stops Blender without a message. Check that every frame exists first.
- The kits here cut in numpy and ffmpeg instead, which avoids all of this and is faster.

## Audio and video files

- Colour: sRGB pictures need `out_color_matrix=bt709` and bt709 tags when they become H.264, or players show
  them washed out or too dark (`filmtools.COLOUR` and `TAGS`).
- faster-whisper 1.2 can't open files with some versions of PyAV (`metadata_errors`); give it the samples as a
  numpy array instead of a path.
- Whisper in MLX (`mlx-community/whisper-large-v3-turbo`) arrives without its word list; load it with
  `WhisperProcessor.from_pretrained("openai/whisper-large-v3-turbo")` and set `model._processor`.
