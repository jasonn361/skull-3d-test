# 3D skull study page (test build)

A small web page for learning the bones of the skull in 3D, with a one-button
device test that measures how smoothly a tablet, phone or laptop can show it.
Everything runs in the browser. The pages send nothing anywhere; settings and the
latest device test result stay on the device. (GitHub Pages, the host, keeps ordinary
visit logs such as IP addresses.)

- `index.html` is the skull: 51 parts (22 bones, the hyoid and 28 teeth), in Vietnamese with an English switch.
- `test.html` is the device test.
- `credits.html` has the full credits and licences.

This is an early test build, not a finished course.

## Credits and licences

**3D models** (`models/*.glb`) and the picture in `test-assets/` are derived from
[Z-Anatomy](https://z-anatomy.com), an open 3D atlas of anatomy shared under CC BY-SA 4.0,
which is built on the BodyParts3D data. The credit lines the licences ask for:

> "BodyParts3D, © The Database Center for Life Science licensed under CC Attribution-Share Alike 2.1 Japan"
>
> mixed and modified by 'Z-anatomy.com'
>
> "Z-Anatomy - The libre 3D atlas of anatomy - CC-BY-SA 4.0"

What was changed here: only the skull was taken (22 bones, the hyoid and 28 teeth); the model was
simplified into three detail levels, small faults in its surfaces were repaired and shading data was added.
These modified models and the picture are shared under the same licence,
[CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).
Full credits, with links to the BodyParts3D terms and to Z-Anatomy's licence file, are in [credits.html](credits.html).

**Libraries** in `vendor/`: three.js and three-mesh-bvh, both under the MIT licence (texts in `licenses/`).

**Memory tips** in `content/` are drafts written for this project. They are not official course-book text.
