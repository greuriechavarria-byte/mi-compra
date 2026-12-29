# Mi compra del súper

App web para armar la compra del supermercado con el dinero disponible.

Cada lunes, GitHub Actions lee los precios públicos de Jumbo, Merca Jumbo e Iberia y publica la app en GitHub Pages. Para hacerlo en cualquier momento: pestaña **Actions**, "Actualizar precios y publicar", **Run workflow**.

- `precios.js`: los precios. Lo escribe `precios/actualizar.py`.
- `precios/fuentes.json`: qué artículo de cada tienda corresponde a cada producto.
- `precios/pendientes.json`: cambios de más de 60% que esperan una segunda lectura y artículos que dejaron de aparecer.
- `recetas.js`: recetas y dibujos.

Si una tienda no contesta, se conservan sus precios anteriores y GitHub manda un correo.
