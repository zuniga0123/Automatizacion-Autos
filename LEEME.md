# Automatización de Autos

Programa local para generar autos judiciales en Word (.docx) a partir de un Excel que diligencia el
sustanciador después de revisar el expediente. Un archivo por auto, editable en Word.

Autos que genera:

| Trámite | Autos |
|---|---|
| Demanda | admite · inadmite · rechaza (por no subsanar, por competencia, intervención *ad excludendum*) |
| Contestación de la demanda | tiene por contestada · inadmite · tiene por no contestada · admite o rechaza la reforma · fija fecha de audiencia |
| Acción de tutela | admite (niega, concede o deja para el fallo la medida provisional) · inadmite · rechaza (no corrigió, temeridad, cosa juzgada) · remite por competencia |

> Los textos de **temeridad**, **cosa juzgada** y **medida provisional que se resolverá en el fallo** son
> borradores nuevos (versión 1.2.0): mientras el despacho no los apruebe, la app avisa «BORRADOR PARA
> REVISIÓN» en la vista previa.

El régimen procesal se escoge por la **fecha de radicación**: desde el 2 de abril de 2026, Ley 2452 de
2025 (nuevo CPTSS); antes, el CPTSS anterior. La tutela sigue el Decreto 2591 de 1991.

---

## 1. Privacidad: todo queda en el equipo

- La app corre en `http://127.0.0.1:8000`, que es **este mismo equipo**. No envía nada a internet.
- Internet solo se usa al **instalar o actualizar** el programa (descarga el código y las librerías).
- Los datos de los expedientes están en `datos\expedientes.xlsx`; los autos generados, en `salida\`.
  No los envíe por correo ni los suba a ninguna nube.
- El repositorio de GitHub (<https://github.com/zuniga0123/Automatizacion-Autos>) lleva **solo el
  código**: nunca expedientes, Excel del despacho, modelos reales, imágenes del despacho ni autos
  generados (lo impide el archivo `.gitignore`). Tampoco trae los datos de ningún despacho: el nombre del
  juzgado, la dirección, el correo, el juez, el secretario y los sustanciadores se escriben en
  Configuración y quedan solo en el equipo.
- Los autos no llevan firma escaneada: solo el nombre del juez.
- La vista «Ver como Word» usa dos librerías que vienen con el programa (`app\web\vendor\`, con su
  licencia y su origen en `LEEME.txt`); corren en el navegador y no se conectan a internet.
- La telemetría de las librerías del servidor (OpenTelemetry) está apagada desde el programa.

---

## 2. Instalación en un equipo nuevo

Requisitos: Windows 10 u 11, Word, Chrome e internet durante la instalación.

1. Descargue `instalar_autos.bat`: abra
   <https://github.com/zuniga0123/Automatizacion-Autos/blob/main/app/windows/instalar_autos.bat> y use el
   botón *Download raw file* (la flecha hacia abajo, arriba a la derecha del archivo).
2. Haga doble clic. El instalador:
   - instala Python 3.12 si el equipo no lo tiene (para el usuario, sin permisos de administrador);
   - descarga el programa en `C:\Users\<usuario>\AutomatizacionAutos`;
   - instala las librerías, crea el Excel en blanco, las plantillas y un **acceso directo en el escritorio**
     llamado *Automatización de Autos*.
3. Abra la app con el acceso directo. Se abre una ventana negra (el programa) y Chrome con la app.
   **Para cerrar la app, cierre la ventana negra.**

> El instalador descarga el código de `zuniga0123/Automatizacion-Autos` (rama `main`). Si el
> repositorio cambia de nombre o de dueño, cambie `REPO` y `RAMA` al inicio de
> `app\windows\instalar_autos.bat`.

### Instalación sin GitHub (copiando la carpeta)

Con Python 3.12 instalado en el otro equipo, copie la carpeta `app\` a una carpeta nueva (sin `.venv\`,
`datos\` ni `salida\`) y, en PowerShell, dentro de esa carpeta:

```powershell
py -3.12 -m venv .venv
```

```powershell
.venv\Scripts\python.exe -m pip install -r app\requirements.txt
```

```powershell
.venv\Scripts\python.exe -m app.instalar
```

### Actualizar el programa

Cierre la app y haga doble clic en `actualizar_autos.bat` (en la carpeta de instalación). Reemplaza solo
el programa (`app\`). **No toca** `datos\`, `salida\` ni las plantillas que el despacho haya modificado:
las plantillas que nadie tocó se renuevan solas (con copia en `plantillas\copias\`); si usted modificó
una, se conserva y el actualizador le avisa. A un `bloques.docx` modificado solo se le agregan al final
los bloques nuevos de la versión, sin cambiar los suyos.

Al abrir la app tras una actualización, el Excel de expedientes se pone al día **sin tocar ningún dato**,
con copia previa en `datos\copias\`: agrega las columnas nuevas al final, refresca las listas
desplegables, rehace la hoja Diccionario y el resaltado en amarillo. Si el Excel está abierto, lo intenta
la próxima vez.

---

## 3. Primer uso (una sola vez)

En la app, pestaña **Configuración**:

1. **Datos del despacho**: nombre del juzgado, dirección, correo, juez (y si es «La juez» o «El juez»),
   secretario, fórmula de cierre. Una instalación nueva los trae con marcadores «…»: la app muestra un
   aviso amarillo, y los autos salen con esos marcadores hasta que se escriben. Se guardan en
   `datos\despacho.xlsx`, que no sale del equipo ni se borra al actualizar.
2. **Logo y escudo**: cargue las imágenes del membrete (PNG o JPG). Se guardan en
   `plantillas\imagenes\` y no salen del equipo.
3. **Sustanciadores**: iniciales que van al pie de cada auto (cambie la fila de ejemplo «ABC»).
4. **Catálogo**: falencias de la demanda, defectos de la contestación y requerimientos de la tutela,
   con su texto y la norma de cada régimen. Puede agregar o corregir textos.

Pestaña **Calendario**: confirme los festivos de cada año (vea el punto 6).

### Modo práctica (para aprender sin tocar los datos reales)

Doble clic en `practicar_autos.bat`. Abre la app con **expedientes ficticios** y la cabecera en morado:

- usa su propia carpeta, `practica\`, con sus propios Excel; los datos del despacho no se tocan (la
  primera vez copia el membrete, las firmas, el catálogo y los festivos de `datos\despacho.xlsx`);
- los Word que genere quedan en `practica\salida\`, con «PRÁCTICA» al inicio del nombre;
- el botón **Restablecer los datos de práctica** deja los expedientes ficticios como venían;
- puede tenerse abierta al mismo tiempo que la app real: usa otra dirección (`http://127.0.0.1:8100`).

---

## 4. Uso diario

1. Revise el expediente y decida qué auto corresponde.
2. Diligencie el Excel (`datos\expedientes.xlsx`, o desde la pestaña **Expedientes y datos** de la app):

   | Hoja | Qué lleva |
   |---|---|
   | Expedientes | una fila por proceso: radicado, clase de proceso, fecha de radicación |
   | Partes | demandantes, demandados, accionantes, accionados, vinculados (una fila por cada uno) |
   | Autos | una fila por auto: ID, radicado, tipo, fecha y las columnas que el caso necesite |
   | Falencias | inadmisión de demanda o tutela: una fila por falencia (del catálogo) |
   | Contestaciones | auto sobre la contestación: una fila por demandado |
   | Tutela | datos del auto de tutela |
   | Apoderados | personerías que se reconocen en el auto |
   | Control_Términos, Historial | las llena la app; no las modifique |

   La hoja **Guía** del Excel explica cada paso y la hoja **Diccionario** explica cada columna: para qué
   sirve, si es obligatoria, qué tipo de dato lleva y qué valores admite. Cada columna tiene además una
   nota de ayuda. **Una celda en amarillo es un dato obligatorio que falta** en una fila ya empezada.
   **Guarde y cierre el Excel** antes de generar: la app no puede escribir en él si está abierto.
3. En la pestaña **Autos**, abra el auto: la **vista previa** muestra el texto completo.
   - Puede corregir cualquier párrafo, poner negrilla, agregar, mover o borrar párrafos y
     renumerar los ordinales. Lo que aparezca entre «» es un dato que falta.
   - A la derecha están los errores (impiden generar), los avisos y el cálculo de términos. La app revisa,
     entre otras cosas, que un rechazo no se profiera antes de que venza el término, que las fechas de los
     escritos no sean posteriores al auto, que el estado no sea anterior al auto inadmisorio, que el informe
     de tutela sea de uno a tres días y que no haya dos autos con el mismo ID.
   - **Ver como Word** muestra el documento tal como quedará (membrete, márgenes, letra), con lo que haya
     editado, sin guardarlo. Un auto largo se ve como una sola página continua: los saltos de página
     reales solo se ven en Word.
4. **Generar Word**: el archivo queda en `salida\<radicado>\` con el nombre del auto
   (p. ej. `Auto Inadmite Demanda 099-2026-00001.docx`). Puede generar varios a la vez marcándolos
   en la lista (**Generar seleccionados**).
5. Abra el Word, revíselo y ajústelo si hace falta. La fila del Excel queda en estado «Generado».

La app hace una copia diaria del Excel antes de escribir en él (`datos\copias\`).

---

## 5. Términos de los autos inadmisorios

Cada inadmisorio generado queda en la pestaña **Términos** (hoja *Control_Términos*). Un número sobre la
pestaña indica cuántos términos están vencidos (rojo) o vencen hoy (ámbar) sin que se haya preparado el auto
siguiente.

- Escriba la **fecha del estado** cuando se notifique: la app calcula el vencimiento en días hábiles
  (descuenta festivos, vacancia judicial, Semana Santa y cierres extraordinarios).
- La situación muestra *En término*, *Vence hoy* o *Vencido*.
- **Subsanó**: prepara el auto siguiente (por ejemplo, admite la demanda subsanada).
- **Preparar rechazo**: si venció sin subsanar, crea la fila del auto de rechazo con las fechas ya
  llenas; revísela y genérela como cualquier otro auto.
- **Resuelto**: cierra el control.

---

## 6. Festivos: cada año

Los términos necesitan los festivos del año. Cuando falten los del año siguiente, la app lo avisa en
la parte superior de la pantalla. En **Calendario** → el año pendiente: la app propone los festivos según la Ley 51
de 1983 y la Semana Santa; **verifíquelos con el calendario oficial** y confírmelos. También puede
ajustar la vacancia judicial y registrar cierres extraordinarios (paros, suspensiones de términos).

---

## 7. Plantillas (para cambiar textos o formato)

Están en `plantillas\` (Configuración → *Abrir carpeta de plantillas*):

- `bloques.docx`: los párrafos de cada auto. Cada bloque tiene un código (p. ej. `INAD_MOTIVA`) y su
  texto; los datos van entre `{{ }}`. Puede corregir la redacción en Word respetando esas marcas.
  Las primeras páginas del archivo explican cómo.
- `base_auto.docx` y `base_tutela.docx`: hoja oficio, márgenes, membrete, estilos, encabezado y pie.
  Los estilos «Auto …» definen la letra de cada clase de párrafo.

Si una plantilla se daña: Configuración → **Restaurar plantillas de fábrica** (guarda copia de las
suyas en `plantillas\copias\`).

---

## 8. Problemas frecuentes

| Problema | Solución |
|---|---|
| «El Excel está abierto» | Cierre `expedientes.xlsx` en Excel y vuelva a intentar. |
| «Faltan los festivos de 2027» | Confírmelos en Calendario (punto 6). |
| El navegador no abre la app | Abra en Chrome la dirección que muestra la ventana negra (normalmente `http://127.0.0.1:8000`; si otro programa usa ese puerto, la app toma el siguiente libre: 8001, 8002…). Si no carga, cierre la ventana negra y abra de nuevo el acceso directo. |
| La ventana negra se cierra sola | Ejecute `iniciar_autos.bat` desde la carpeta de instalación y lea el mensaje de error. |
| El auto sale con «dato» entre comillas angulares | Falta esa información en el Excel; complétela o corríjala en la vista previa. |
| Quiero deshacer un cambio en el Excel | Use la copia del día en `datos\copias\`. |

---

## 9. Para otros despachos

Instale igual (punto 2) y cambie en Configuración los datos del despacho, el logo, el escudo, los
sustanciadores y el catálogo. Si el despacho redacta distinto, ajuste `plantillas\bloques.docx`.

---

## Carpetas

```
AutomatizacionAutos\
├─ app\                 programa (lo único que viene del repositorio)
├─ datos\               expedientes.xlsx, despacho.xlsx y copias   ← datos del despacho
├─ plantillas\          bloques.docx, base_auto.docx, base_tutela.docx, imagenes\, copias\
├─ salida\              autos generados, una carpeta por radicado
├─ practica\            datos y autos del modo práctica (ficticios)
├─ .venv\               Python y librerías
├─ iniciar_autos.bat    abre la app
├─ practicar_autos.bat  abre la app en modo práctica
└─ actualizar_autos.bat actualiza el programa
```

Para desarrolladores: pruebas con datos ficticios

```powershell
.venv\Scripts\python.exe -m pruebas.test_textos_terminos
```

```powershell
.venv\Scripts\python.exe -m pruebas.test_recetas
```
