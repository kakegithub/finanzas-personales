# Finanzas personales

Plataforma web para organizar ingresos, gastos y patrimonio, y apartar
automáticamente una reserva configurable (10 % por defecto). Cada usuario
dispone de un espacio privado con dashboard, gráficos de evolución, historiales
filtrables y ajustes propios.

La aplicación está construida con Django y una arquitectura modular: cualquier
app que herede del `AppConfig` de la plataforma aparece sola en el menú lateral
y puede publicar tarjetas en el dashboard global.

---

## Funcionalidades

- Registro, inicio y cierre de sesión con el sistema de autenticación de Django.
- Datos totalmente aislados por usuario: las consultas, ediciones y borrados
  solo alcanzan los registros del usuario autenticado.
- Dashboard global con las tarjetas que publica cada módulo.
- Módulo **Ingresos**:
  - Alta, edición y borrado de ingresos (fecha, concepto, importe, categoría y
    notas).
  - Cálculo de total, reserva y disponible con `Decimal` y redondeo financiero
    a dos decimales.
  - Porcentaje de reserva configurable por usuario (0–100 %).
  - Resumen del mes, reserva del mes, disponible y total anual.
  - Gráfico de evolución mensual con Chart.js.
  - Historial paginado con filtros por año, mes y categoría.
  - Vista previa de la reserva mientras se escribe el importe.
- Módulo **Gastos**:
  - Gastos fijos recurrentes con plantilla (nombre, categoría, importe
    estimado y estado activo) y un registro real por mes.
  - Generación automática del mes con importe precargado desde el mes anterior
    o el estimado, y confirmación en un clic.
  - Histórico por gasto fijo con su evolución mensual y media.
  - Gastos opcionales puntuales con fecha, concepto, importe, categoría y notas.
  - Categorías propias por usuario, con ocho categorías iniciales.
  - Dashboard con totales del mes, comparativa fijos/opcionales, reparto por
    categoría y cálculo de libre tras reserva y gastos.
  - Listado unificado de movimientos con filtros por año, mes, tipo y categoría.
- Módulo **Patrimonio**:
  - Cuentas bancarias, efectivo e inversiones, con tipos personalizables y seis
    tipos iniciales cargados por migración.
  - Valor actual en euros con histórico por cada actualización, formulario
    rápido para actualizar todos los saldos y activos archivables.
  - Importe invertido opcional y cálculo de ganancia/pérdida en EUR y porcentaje.
  - Tarjetas de efectivo, inversiones y total, filtros, dos gráficos de reparto
    y evolución del patrimonio por bloque.
  - Tarjeta de patrimonio total integrada en el dashboard principal.
- Interfaz responsive en español, con modo claro/oscuro, tipografía Inter,
  iconos Lucide y formato español de fechas e importes (`1.234,56 €`,
  `15/12/2026`).
- Activos frontend servidos localmente: la aplicación funciona sin CDN.
- Tests de servicios, formularios, vistas, permisos y comando de datos demo.

## Stack

| Capa          | Tecnología                                          |
| ------------- | --------------------------------------------------- |
| Backend       | Python 3.12+ · Django 6.1.4                          |
| Base de datos | SQLite en desarrollo · PostgreSQL preparado en prod |
| Frontend      | Tailwind CSS 4.3.5 · JavaScript sin framework        |
| Gráficos      | Chart.js 4.6.2                                      |
| Iconos        | Lucide 1.88.0                                       |
| Tipografía    | Inter Variable (local)                              |
| Testing       | pytest · pytest-django                              |
| Calidad       | ruff                                                |

## Estructura

```text
finanzas/
├── config/
│   ├── settings/          # base.py, dev.py y prod.py
│   ├── formats/es/        # formatos españoles del proyecto
│   ├── urls.py
│   ├── wsgi.py
│   └── asgi.py
├── apps/
│   ├── core/              # layout, dashboard, ajustes, módulos, componentes
│   ├── accounts/          # usuario personalizado y autenticación
│   ├── ingresos/          # modelo, servicios, vistas, plantillas y tests
│   ├── gastos/            # fijos, opcionales, categorías y sus gráficos
│   └── patrimonio/        # cuentas, inversiones, histórico y gráficos
├── assets/css/input.css   # entrada de Tailwind
├── static/                # CSS compilado, JS y activos vendorizados
├── templates/             # errores 403, 404 y 500
├── scripts/               # copia de activos de node_modules
├── demo.sqlite3           # base demo limpia, solo con el usuario demo
├── manage.py
├── package.json
├── pyproject.toml
├── requirements.txt
├── requirements-dev.txt
└── LICENSE                # licencia MIT del proyecto
```

Cada app es autocontenida: modelos, formularios, vistas, URLs, plantillas,
servicios y tests viven dentro de `apps/<nombre>/`.

## Puesta en marcha

Requisitos: **Python 3.12+** y **Node.js 20+** (solo para recompilar los
estilos).

```bash
# 1. Entorno virtual y dependencias
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt

# 2. Activos frontend
npm install
npm run assets:vendor              # Lucide, Chart.js e Inter a static/
npm run css:build                  # compila static/css/app.css

# 3. Configuración
cp .env.example .env
# Edita .env y cambia DJANGO_SECRET_KEY
```

**4. Base de datos: elige UNA de las opciones siguientes.**

**Opción A: usar la base demo ya preparada.** Es la forma más rápida de probar
la aplicación. Copia el archivo incluido en el repositorio y trabaja siempre
sobre esa copia local:

```bash
cp demo.sqlite3 db.sqlite3            # Windows: copy demo.sqlite3 db.sqlite3
python manage.py migrate              # aplica migraciones nuevas, si las hubiera
```

**Opción B: crear una base vacía y generar los datos de ejemplo.**

```bash
python manage.py migrate
python manage.py seed_demo
python manage.py seed_gastos
python manage.py seed_patrimonio
```

**5. Arrancar la aplicación.**

```bash
python manage.py runserver
```

Abre <http://127.0.0.1:8000/>. La base demo incluida y el comando `seed_demo`
utilizan estas credenciales:

```text
Usuario:    demo
Contraseña: Demo12345!
```

`demo.sqlite3` contiene únicamente el usuario demo, datos ficticios con todos
los importes a `0,00 €` y ninguna sesión iniciada. Al copiarla a `db.sqlite3`,
la base de trabajo queda ignorada por Git y el archivo demo original permanece
inalterado. **No uses esta base ni sus credenciales en producción.**

Los datos demo se generan desde enero del año pasado hasta el mes actual, sin
fechas futuras. `seed_demo` crea ingresos y `seed_gastos` crea categorías,
plantillas fijas con histórico mensual y gastos opcionales. Todos los importes
sembrados quedan a `0,00 €` para que puedas sustituirlos por los reales. Los
comandos son idempotentes: puedes ejecutarlos varias veces sin duplicar
registros. Ten en cuenta que `seed_demo` restablece la contraseña del usuario
indicado cada vez que se ejecuta. Para regenerar los datos demo:

```bash
python manage.py seed_demo --reset
python manage.py seed_gastos --reset
python manage.py seed_patrimonio --reset
```

### Variables de entorno

`.env.example` documenta todas las variables. Las importantes:

- `DJANGO_SECRET_KEY`: obligatoria en producción.
- `DJANGO_DEBUG`: `True` en desarrollo, `False` en producción.
- `DJANGO_ALLOWED_HOSTS`: lista separada por comas.
- `DATABASE_URL`: si se omite, se usa `db.sqlite3` en la raíz del proyecto.
- `EMAIL_URL`: servidor SMTP en producción. En desarrollo los correos se
  imprimen en la consola.

## Comandos útiles

```bash
python manage.py runserver          # servidor de desarrollo
python manage.py migrate            # aplica migraciones
python manage.py makemigrations     # crea migraciones tras cambiar modelos
python manage.py seed_demo          # carga/actualiza ingresos de ejemplo
python manage.py seed_demo --reset  # borra y vuelve a crear los ingresos demo
python manage.py seed_gastos        # carga/actualiza gastos de ejemplo
python manage.py seed_gastos --reset # borra y vuelve a crear los gastos demo
python manage.py seed_patrimonio  # crea cuentas e inversiones iniciales a 0,00 €
python manage.py seed_patrimonio --reset # reinicia solo el patrimonio demo
python manage.py createsuperuser    # acceso al admin en /admin/
python manage.py check              # comprobaciones de Django

npm run css:watch                   # Tailwind en modo vigilancia
npm run css:build                   # CSS minificado para producción
npm run assets:vendor               # vuelve a copiar los activos vendorizados
```

## Tests y calidad

```bash
python -m pytest          # 128 tests
ruff check .              # lint
ruff format --check .     # formato
```

La lógica monetaria está concentrada en `apps/ingresos/services.py`,
`apps/gastos/services.py`, `apps/patrimonio/services.py` y
`apps/core/formatting.py`, y se prueba de forma independiente de las vistas.

## Cómo se calcula la reserva

```text
reserva_ingreso = redondear_2(importe × porcentaje / 100)
disponible      = importe − reserva_ingreso
```

Cada ingreso se redondea individualmente y los totales suman esas reservas ya
redondeadas. Así las filas del listado, las tarjetas y el gráfico siempre
cuadran al céntimo. El redondeo es *half-up*, el habitual en importes
financieros.

El porcentaje vive en `core.AjustesUsuario` (OneToOne con el usuario) y se crea
de forma perezosa la primera vez que se necesita. Cambiarlo en **Ajustes**
recalcula todos los resúmenes al vuelo, sin tocar los importes guardados.

## Cómo funcionan los gastos

- **Gastos fijos**: cada plantilla activa genera una fila por mes. El importe
  se precarga con el registro más reciente anterior o, si no existe, con el
  importe estimado. Al confirmar, se guarda el importe real de ese mes.
- **Gastos opcionales**: se registran con fecha y no participan en la
  generación mensual.
- **Totales del mes**: `total = fijos + opcionales`, ambos redondeados a dos
  decimales.
- **Libre**: `libre = ingresos − reserva − gastos`, calculado con los servicios
  de ambos módulos sin acoplar sus modelos.
- **Histórico**: desactivar una plantilla deja de generar meses nuevos, pero
  conserva todos los registros anteriores. La media de un gasto fijo usa los
  meses confirmados o, si aún no hay ninguno, los importes precargados.

## Añadir un módulo nuevo

Supongamos un módulo de presupuestos. El menú se actualiza solo; no hay que
editar `core`.

1. Crea la app y sus archivos:

   ```bash
   mkdir -p apps/presupuestos
   python manage.py startapp presupuestos apps/presupuestos
   ```

2. Crea `apps/presupuestos/apps.py` heredando del contrato de la plataforma:

   ```python
   from apps.core.modules import DashboardCard, FinanceModuleConfig


   class PresupuestosConfig(FinanceModuleConfig):
       name = "apps.presupuestos"
       verbose_name = "Presupuestos"

       module_label = "Presupuestos"
       module_icon = "target"  # nombre de icono Lucide
       module_url_name = "presupuestos:dashboard"  # URL que abre el módulo
       module_order = 30  # orden en el menú
       module_description = "Define límites de gasto por categoría."

       def get_dashboard_cards(self, user):
           # Opcional: tarjetas que aparecen en el dashboard global.
           return [
               DashboardCard(
                   label="Presupuesto del mes",
                   value="0,00 €",
                   hint="Aún sin datos",
                   icon="target",
                   tone="violet",  # emerald, amber, sky o violet
               )
           ]
   ```

3. Registra la app en `config/settings/base.py`:

   ```python
   LOCAL_APPS = [
       "apps.accounts.apps.AccountsConfig",
       "apps.core.apps.CoreConfig",
       "apps.ingresos.apps.IngresosConfig",
       "apps.gastos.apps.GastosConfig",
       "apps.presupuestos.apps.PresupuestosConfig",
   ]
   ```

4. Añade sus rutas en `config/urls.py`:

   ```python
   urlpatterns = [
       # ...
       path("presupuestos/", include("apps.presupuestos.urls")),
   ]
   ```

5. Define al menos una vista con nombre `dashboard` en `apps/presupuestos/urls.py`:

   ```python
   from django.urls import path
   from . import views

   app_name = "presupuestos"

   urlpatterns = [
       path("", views.DashboardView.as_view(), name="dashboard"),
   ]
   ```

Con eso, el módulo aparece automáticamente en la barra lateral y sus tarjetas
en el dashboard global. Para que el elemento de menú exista deben estar
definidos `module_label` y `module_url_name`; si la URL aún no existe, el
módulo simplemente se omite hasta que se incluya.

> Importante: en `INSTALLED_APPS` usa la ruta completa a la clase `AppConfig`
> (`apps.gastos.apps.GastosConfig`), no solo `"apps.gastos"`, para que se
> apliquen los metadatos del módulo.

## Privacidad y publicación

- `db.sqlite3` es la base de trabajo local y está excluida mediante `.gitignore`:
  puede contener cuentas, sesiones y datos financieros personales. No la subas.
- `.env` también está excluido porque contiene la clave secreta y otra
  configuración local. Publica únicamente `.env.example`, que usa marcadores.
- `demo.sqlite3` es la única base preparada para publicar: se genera desde cero,
  incluye solo al usuario `demo`, no contiene sesiones y todos sus importes son
  ficticios e inicialmente `0,00 €`.
- La contraseña demo es pública y está pensada solo para probar la aplicación en
  local. En producción crea una base nueva y usuarios con credenciales propias.

## Producción

1. Variables de entorno:

   ```bash
   DJANGO_SETTINGS_MODULE=config.settings.prod
   DJANGO_SECRET_KEY=<clave-larga-y-aleatoria>
   DJANGO_ALLOWED_HOSTS=finanzas.example.com
   DATABASE_URL=postgres://usuario:password@localhost:5432/finanzas
   EMAIL_URL=smtp://usuario:password@smtp.example.com:587/?use_tls=true
   ```

2. Dependencias, estáticos y migraciones:

   ```bash
   pip install -r requirements.txt
   npm ci
   npm run assets:vendor
   npm run css:build
   python manage.py collectstatic --noinput
   python manage.py migrate
   ```

3. Servidor:

   ```bash
   gunicorn config.wsgi:application --bind 0.0.0.0:8000
   ```

   WhiteNoise sirve los estáticos con hash y compresión. Si hay un proxy
   inverso terminando TLS, activa `DJANGO_BEHIND_PROXY=True`. `prod.py` ya
   aplica HSTS, cookies seguras, `SECURE_SSL_REDIRECT` y cabeceras de
   seguridad; revisa `DJANGO_SECURE_HSTS_SECONDS` antes del primer despliegue.

4. Alternativa con SQLite: no definas `DATABASE_URL`. Para un uso real se
   recomienda PostgreSQL, incluido en `requirements.txt` mediante `psycopg`.

## Decisiones de diseño

- **Usuario personalizado desde el inicio** (`accounts.Usuario`): añadir campos
  de perfil más adelante no requiere migrar el modelo de usuario de Django.
- **Registro de módulos por `AppConfig`**: el menú y el dashboard se alimentan
  de `apps.core.context_processors.navegacion` y de
  `FinanceModuleConfig.get_dashboard_cards()`. Añadir una app no obliga a tocar
  el núcleo.
- **Servicios separados de las vistas**: la aritmética financiera, los filtros
  y las series del gráfico son funciones puras y testeables.
- **Reservas redondeadas por ingreso**: evita descuadres entre filas y totales.
- **Formularios localizados**: los importes aceptan `1234,56`, `1.234,56` y
  `1234.56`; las fechas se muestran como `d/m/Y`.
- **Tailwind compilado y activos vendorizados**: sin dependencia de CDN en
  desarrollo ni en producción.
- **Aislamiento por usuario**: todas las querysets de edición/borrado filtran
  por `usuario=request.user`, de modo que los IDs ajenos devuelven 404.

## Autor y contacto

Aplicación desarrollada por **Kake**. Para dudas, sugerencias o incidencias,
puedes escribir a
[ricardoespineiradiaz@gmail.com](mailto:ricardoespineiradiaz@gmail.com).

## Licencia

El código de este proyecto se publica bajo la **licencia MIT**. Consulta el
archivo [LICENSE](LICENSE) para leer el texto completo.

## Licencias de terceros

Las licencias de Lucide, Chart.js e Inter se copian junto a los activos en
`static/vendor/`. Tailwind CSS se usa como herramienta de compilación.
