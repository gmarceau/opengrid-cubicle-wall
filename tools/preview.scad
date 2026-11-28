// Renders a mesh for a preview PNG. Used by the Taskfile:
//   openscad --render --autocenter --viewall -o x.png -D 'file="/abs/path/x.stl"' tools/preview.scad
file = "";
import(file);
