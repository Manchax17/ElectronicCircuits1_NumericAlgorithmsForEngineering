# Esqueleto de ecuaciones y traza del Sprint 3
Rama `esqueleto`, basada en el `develop` que integró el PR #13 (`006e866`).
Esqueleto de colaboración; no activa una vista nueva ni entrega una solución del circuito.

## Specs
- S1. “vamos a subirlo al repositorio un esqueleto acerca de lo que se tiene que hacer” y “en una nueva rama llamada esqueleto”.
- S2. “la forma de desarrollar las ecuaciones y el sistema de ecuaciones lineales pero con relacion al netlist que se tiene, por asi decirlo los nodos pues construirlo a ecuaciones”.
- S3. “seria bueno tambien poder ver que tanto van cambiando las iteraciones” y “no se muestra como el paso a paso del metodo como tal, entonces basicamente es eso (tambien junto con un contexto de como cambia)”.
- S4. “no quiero que añadas lo que van a hacer mis compañeros que uno va a implementar heuristicas como la thevenin, por ejemplo que funciona para arreglar el circuito que esta en warning o en peligro, mientras que la otra simplemente se trata de hacer la heuristica para el SOR (lo que te dije anteriormente)”.
- S5. “la persona de frontend es la misma que esta trabajando la parte de analisis de datos” y “la parte del ingeniero numerico es la misma que el que implementa SOR, SSOR y asi en el backend”.
- S6. “para horita no vamos a generar un resultado aun, sino que vamos a generar un esqueleto en una nueva rama” y “para luego yo mandar la PR de esa rama a la develop”.

## Tasks
- T1 — S1–S6 — contrato sin activar, articulación entre capas y pruebas de la API vigente — escritor acotado — verificado; commit `chore(sprint3): preparar el esqueleto de ecuaciones y traza` (esta unidad).

## Log
- L1. OK, esta bien, pero entonces vamos a hacer el esqueleto, vamos a subirlo al repositorio un esqueleto acerca de lo que se tiene que hacer

  Acuerdate que lo que quiero hacer es como la forma de desarrollar las ecuaciones y el sistema de ecuaciones lineales pero con relacion al netlist que se tiene, por asi decirlo los nodos pues construirlo a ecuaciones y seria bueno tambien poder ver que tanto van cambiando las iteraciones, porque entiendo que alli se muestra como el error y la convergencia y esas cosas, pero no se muestra como el paso a paso del metodo como tal, entonces basicamente es eso (tambien junto con un contexto de como cambia)

  Todo esto me gustaria que lo hicieras en una nueva rama llamada esqueleto en la que no quiero que añadas lo que van a hacer mis compañeros que uno va a implementar heuristicas como la thevenin, por ejemplo que funciona para arreglar el circuito que esta en warning o en peligro, mientras que la otra simplemente se trata de hacer la heuristica para el SOR (lo que te dije anteriormente)

  Pues la persona de frontend es la misma que esta trabajando la parte de analisis de datos, entonces pues seria complementar esa parte, la parte del ingeniero numerico es la misma que el que implementa SOR, SSOR y asi en el backend, entonces ten en cuenta eso para horita no vamos a generar un resultado aun, sino que vamos a generar un esqueleto en una nueva rama, me voy a ir un momento entonces cuando hallas terminado me avisas unicamente cuando hayas terminado para luego yo mandar la PR de esa rama a la develop
- L2. Alcance verificado: dos pruebas enfocadas en Python 3.12 y 3.14, suite completa de 136 pruebas en Python 3.14 y compilación TypeScript/Vite. La API sigue devolviendo ecuaciones e instantáneas; la nueva pieza visual no está montada. La PR y el merge quedan a cargo del líder.
