# WakeChart — Propuestas de mejora

**Origen:** uso real de WakeChart 0.3.0 en SecNexus, cierre de T001.  
**Fecha:** 2026-12-01.  
**Referencia:** `secnexus.html`, HEAD `65aec18`, rama `main`.  
**Estado:** backlog propuesto; no constituye una decisión de implementación.

## Contexto

SecNexus cuenta con 60 entregables, 143 dependencias y cinco commits clasificados. Tres entregables están cerrados, uno está comprometido y 56 son provisionales. Los 57 entregables pendientes no tienen fechas estimadas, por decisión explícita de no inventar un calendario sin capacidad de desarrollo calibrada.

El caso permite identificar mejoras que beneficiarían a cualquier proyecto que utilice WakeChart con planificación incremental, agentes de IA y trazabilidad basada en Git.

## Resumen de prioridades

| ID | Mejora | Prioridad propuesta |
|---|---|---|
| WC-01 | Vista de dependencias independiente del calendario | Alta |
| WC-02 | Entregables administrativos y métricas de progreso | Media-alta |
| WC-03 | Hitos independientes de las fases | Media-alta |
| WC-04 | Separación entre estado y evidencia temporal | Media |
| WC-05 | Vigencia e historial de notas | Baja |

## WC-01 — Vista de dependencias sin fechas

**Problema observado.** El Gantt solamente dibuja barras para entregables con intervalos reconstruidos o estimaciones. Las conexiones entre entregables requieren que ambos extremos tengan posiciones temporales válidas. En SecNexus, 57 entregables pendientes carecen de fechas, por lo que el Gantt no permite visualizar la mayor parte de las 143 dependencias existentes.

**Propuesta.** Añadir una vista `Dependency Roadmap` complementaria al Gantt, organizada mediante un grafo dirigido acíclico y niveles topológicos, sin necesidad de estimar fechas ni duraciones.

### Alcance sugerido

- Nodos por entregable, con ID, título, estado y fase.
- Aristas orientadas desde el prerrequisito hacia el entregable dependiente.
- Filtros por fase, equipo y estado; búsqueda por ID o título.
- Selección de un nodo para destacar sus prerrequisitos y dependientes, reutilizando el panel de detalle existente.
- Distinción entre trabajo listo para comenzar (todos sus prerrequisitos cerrados) y trabajo bloqueado por dependencias pendientes.
- Agrupación o colapso de fases para controlar la densidad de grafos grandes.

### Criterios de aceptación candidatos

- [ ] Un roadmap sin fechas muestra todos sus nodos y dependencias sin crear estimaciones artificiales.
- [ ] El fixture de SecNexus representa 60 nodos y 143 aristas sin perder relaciones al aplicar la vista inicial.
- [ ] Seleccionar un nodo permite explorar sus dependencias y abrir su detalle.
- [ ] Los filtros funcionan y existe una indicación clara cuando ocultan relaciones.
- [ ] El Gantt histórico continúa funcionando sin regresiones.

**Nota:** la profundidad topológica no equivale a una ruta crítica temporal. No presentar una cadena de dependencias como duración estimada sin evidencia suficiente.

## WC-02 — Entregables administrativos y progreso

**Problema observado.** T052 clasifica el commit de mantenimiento del planner. Es necesario para la trazabilidad, pero su cierre eleva el progreso global del 3,39 % (2/59) al 5 % (3/60) sin añadir una capacidad funcional. En F0, la diferencia es 33,33 % frente a 42,86 %.

**Propuesta.** Permitir identificar entregables administrativos y excluirlos opcionalmente del denominador y numerador de una métrica de progreso de producto, sin perder sus commits ni su visibilidad.

Ejemplo conceptual de extensión del esquema (nombres no definitivos):

```json
{
  "id": "T052",
  "title": "Reconciliar el planner de F0",
  "kind": "administrative",
  "counts_toward_progress": false
}
```

### Criterios de aceptación candidatos

- [ ] Los entregables administrativos siguen visibles y sus commits se clasifican normalmente.
- [ ] El usuario puede distinguir el progreso total del progreso que excluye mantenimiento.
- [ ] SecNexus muestra correctamente ambos indicadores: 3/60 y 2/59; F0: 3/7 y 2/6.
- [ ] Los proyectos existentes conservan su comportamiento por defecto sin migración obligatoria.
- [ ] La definición de fase cerrada, los resúmenes impresos y las exportaciones son coherentes con la métrica elegida.

Evitar duplicar propiedades si una única clasificación es suficiente. Excluir un entregable de una métrica no debe eliminarlo del grafo ni alterar sus dependencias.

## WC-03 — Hitos independientes de las fases

**Problema observado.** El progreso global y el progreso por fase no indican por sí solos si un objetivo de producto está listo. En SecNexus, el MVP operativo (T020) y el MVP validado (T060) son resultados distintos que dependen de entregables de varias fases.

**Propuesta.** Incorporar hitos configurables asociados a uno o varios entregables objetivo, con seguimiento de sus prerrequisitos transitivos y navegación al detalle.

Ejemplos para SecNexus:

| Hito | Entregable objetivo |
|---|---|
| Product Discovery aprobado | T005 |
| MVP privado operativo | T020 |
| MVP validado mediante uso real | T060 |
| Beta pública y decisión de lanzamiento (condicional) | T050 |

### Criterios de aceptación candidatos

- [ ] Un hito puede agrupar trabajo de diferentes fases sin duplicar entregables.
- [ ] El visor muestra los prerrequisitos pendientes y cerrados, sin contar duplicados.
- [ ] T060 no aparece completado únicamente por cerrar T020.
- [ ] Un hito sin fechas sigue siendo utilizable.
- [ ] Las referencias inválidas a entregables se detectan durante la validación.

## WC-04 — Separar estado de planificación y evidencia temporal

**Problema observado.** La leyenda de WakeChart 0.3.0 denomina `committed` y `provisional` como estados estimados aunque los entregables puedan tener `_dates.kind = unknown` y ninguna estimación. El propio modelo ya distingue el estado de la evidencia temporal.

**Propuesta.** Mantener ambas dimensiones independientes en la interfaz y en las exportaciones.

| Estado de planificación | Evidencia temporal posible |
|---|---|
| `committed` | Sin fecha o estimación |
| `provisional` | Sin fecha o estimación |
| `in_progress` | Actividad Git reconstruida, según las reglas vigentes |
| `done` | Actividad Git reconstruida, según las reglas vigentes |

### Criterios de aceptación candidatos

- [ ] La leyenda no llama estimado a un entregable únicamente por su estado.
- [ ] El panel de detalle distingue claramente fecha real de commit, intervalo reconstruido, estimación y fecha desconocida.
- [ ] Los entregables sin fecha no reciben barras o duraciones ficticias.
- [ ] Las etiquetas en español e inglés mantienen la misma semántica.
- [ ] Se conserva la advertencia de que los intervalos reconstruidos no son horas efectivas de trabajo.

## WC-05 — Vigencia e historial de notas

**Problema observado.** El HTML conserva notas iniciales que indican que todavía no existen commits y que hay un calendario orientativo, junto con una nota posterior que documenta cinco commits clasificados y la retirada de las estimaciones. La historia es útil, pero no se distingue explícitamente qué información sigue vigente.

**Propuesta.** Permitir marcar notas como vigentes, históricas o reemplazadas; opcionalmente vincular una nota con aquella que la sustituye. Mantener el historial sin presentar información obsoleta como estado actual.

### Criterios de aceptación candidatos

- [ ] Las notas históricas permanecen consultables.
- [ ] Las notas vigentes se distinguen visualmente de las reemplazadas.
- [ ] Las notas antiguas sin metadatos nuevos siguen siendo compatibles.
- [ ] La clasificación puede conservarse al exportar e importar un bundle.

## Orden de implementación recomendado

1. WC-04: mejora de semántica de alcance reducido.
2. WC-02: métricas de progreso y compatibilidad del esquema.
3. WC-01: vista topológica, principal mejora funcional para roadmaps sin fechas.
4. WC-03: hitos, aprovechando la navegación y el análisis de dependencias.
5. WC-05: mantenimiento del contexto histórico.

Este orden busca equilibrar valor y complejidad; WC-01 sigue siendo la prioridad funcional más alta. No se proponen fechas ni estimaciones de esfuerzo sin inspeccionar el repositorio de WakeChart.

## Evidencias y límites de la revisión

- HTML generado por WakeChart 0.3.0: `secnexus.html` (2026-12-01).
- Datos incorporados: `EMBEDDED`, línea 407.
- Modelo temporal y ruta crítica: funciones `load` y `criticalPath`, líneas 553–619.
- Renderizado y conexiones del Gantt: `renderGantt`, líneas 789–844.
- Métricas globales y por fase: `renderHeader`, líneas 665–708.
- Etiquetas de estados y fechas: `I18N`, líneas 409–503.
- Renderizado de notas: `renderNotes`, líneas 1028–1057.

Las observaciones se basan en la inspección estática del HTML y su JavaScript. No se completó una inspección visual en navegador ni una auditoría del código fuente completo de WakeChart. Los campos de esquema, criterios de aceptación, prioridades e implementación son propuestas para evaluar en el repositorio de la herramienta.

**Separación de proyectos:** estas mejoras pertenecen al backlog de WakeChart y no deben bloquear T002 ni modificar el roadmap de SecNexus.
