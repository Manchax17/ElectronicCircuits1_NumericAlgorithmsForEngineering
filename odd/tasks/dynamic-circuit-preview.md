# Dynamic circuit preview
Feature branch: `feat/esquema-netlist-tinkercad`. Use the loaded electrical topology; the existing 3×3 is the initial example.
No changes to the solver or CSV export; a virtual preview is not evidence of measurements.

## Specs
- S1. “pero en otra rama diferente, por favor”
- S2. “Esquema de la malla cargada (recomendado)” — “Arranca con la 3×3 que ya tienen y se redibuja cuando cargás otra netlist.”
- S3. “yo quiero que se vea como una prueba real, en la que las resistencias esten con sus codigos de colores y todo, pero no quiero que se vea simplemente como una malla como la que se mostraba antes (aunque pues si tiene diseño pues a lo mejor puede quedar bien), sorprendeme”
- S4. “realmente la parte de la 3x3 en tinkercad pues ya esta la 3x3) no es necesario armar la 3x3 sino que hay que compartirla en tinkercad, eso si...”

## Tasks
- T1 — S1–S4 — dynamic frontend preview and optional URL support implemented and verified — bounded writer — commit `feat(frontend): mostrar el banco virtual de la netlist` (this work unit).
- T2 — S4 — verify/configure the existing Tinkercad view link after the owner supplies it — blocked on the circuit's view URL — no commit yet.

## Log
- L1. OK, si, me pareceria oportuno que intentaras integrar esa cosa, pero en otra rama diferente, por favor, porque es que yo tengo bypass para subir a develop, sin embargo puede ser que haciendo esto hayan errores entonces por eso te pido que sea en una rama  diferente, hazlo de la forma ne la que la tenias pensada como primer acercamiento de tinkercad circuits (por cierto, relamente la parte de la 3x3 en tinkercad pues ya esta la 3x3) no es necesario armar la 3x3 sino que hay que compartirla en tinkercad, eso si...

  Pero es que si se pudier automatizar que como podras ver en la aplicacion ahora mismo se puede cambiar el tamaño de la netlist y de acuerdo a eso es que se hace la malla, entonces me gustaria que vieras esa parte, por favor
- L2. No mira, es que pues nosotros ya tenemos la parte del 3x3, no se a que te refieres con el 3x3 equivalente, pero es que quiero ver un circuito por asi decirlo como de ejemplo acerca de lo que se tiene, no se si te referias a esto o es que estaba entendiendo mal
- L3. User selected: 1. Esquema de la malla cargada (recomendado) (value: dynamic)
- L4. OK, pero yo quiero que se vea como una prueba real, en la que las resistencias esten con sus codigos de colores y todo, pero no quiero que se vea simplemente como una malla como la que se mostraba antes (aunque pues si tiene diseño pues a lo mejor puede quedar bien), sorprendeme
- L5. Autodesk does not document a supported importer for dynamically building Tinkercad Circuits from the app netlist. Build the visual from the loaded API structure and make the existing external example optional; its share URL was not supplied. Do not create/publish/share a Tinkercad project from this session.
- L6. Verified three Node tests, production build, mock browser regression, and Chromium against the real FastAPI implementation: canonical 3×3 and color bands, edited resistor, stale netlist, and 50×50 with 4,900 links and 2,500 leaks. Inspected the actual 3×3 render. Tinkercad eligibility was tested with a dummy URL without navigating to it.
