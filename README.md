# Análisis de reservas y cancelaciones en hoteles

Proyecto de análisis exploratorio y dashboard en Excel sobre las reservas de dos hoteles de Portugal, con llegada entre julio de 2015 y agosto de 2017.

## Objetivo

Estudiar cómo evolucionan las reservas y el precio a lo largo del año, de qué países proceden los clientes, qué segmentos de mercado cancelan más y qué características de la reserva se relacionan con la cancelación. Con la segunda fuente se responde a otra pregunta: **¿cambia la cancelación según el tiempo que hizo el día de llegada?**

## Datos y fuentes

| Conjunto | Autores | Archivo |
|---|---|---|
| [Hotel booking demand datasets](https://doi.org/10.1016/j.dib.2018.11.126) | Antonio, de Almeida y Nunes (2019), *Data in Brief* | `datos/originales/hotels.csv` |
| [Open-Meteo, ERA5](https://open-meteo.com/en/docs/historical-weather-api) | Open-Meteo y ECMWF | [Lisboa](datos/originales/Lisboa.csv) y [Faro](datos/originales/Faro.csv) |

El conjunto hotelero contiene dos hoteles: un **hotel de ciudad en Lisboa** (79.330 reservas) y un **hotel resort en el Algarve** (40.060 reservas). Cada fila es una reserva, realizada o cancelada. Se usa la copia publicada por [TidyTuesday](https://github.com/rfordatascience/tidytuesday/tree/master/data/2020/2020-02-11), que une los dos archivos originales en uno. La licencia es CC BY 4.0. Los enlaces, la fecha de descarga y las definiciones de los autores están en [FUENTES.txt](FUENTES.txt).

El original se incluye comprimido, sin cambiar sus datos, en `datos/originales/hotels.zip`. El script `00_extraer_originales.py` recupera el CSV.

El [conjunto final comprimido](datos/limpios/reservas_hoteles_2015_2017.zip) contiene 119.390 filas y 53 columnas. Los scripts lo leen directamente. El análisis usa "119.210 reservas" (se excluyen 180 sin huéspedes).

## Organización

```text
datos/originales/   Archivo sin transformar (comprimido)
datos/limpios/      Datos preparados y revisiones
scripts/            Preparación, análisis, gráficos y dashboard en Python
resultados/         Tablas del análisis e informe final
graficos/           Siete gráficos en PNG
dashboard/          Dashboard de Excel
requirements.txt    Bibliotecas de Python
```

## Pasos realizados

1. Lectura del original, sin tratar «NULL» como dato ausente (los autores indican que significa «no aplica»).
2. Creación de la fecha y el mes de llegada, traducción de categorías y cálculo de noches, huéspedes, estancias realizadas e ingreso estimado.
3. Unión por fecha prevista y zona con 793 días de meteorología por ubicación. Lisboa representa al hotel urbano y Faro al resort del Algarve. Cada reserva tiene una sola coincidencia. Las 119.390 reservas mantienen su fila.
4. Comprobación de valores ausentes, reservas incoherentes, precios extremos y filas repetidas.
5. Análisis descriptivo por hotel y por mes, y ranking de países de origen.
6. Comparación de segmentos de mercado, tipos de depósito y régimen de comidas.
7. Correlaciones de Spearman con la cancelación, cancelación por tramos de antelación y contrastes de hipótesis (chi-cuadrado y Mann-Whitney) con su tamaño del efecto.
8. Creación de gráficos y del dashboard con filtros de año, mes y hotel.

Las decisiones de limpieza se aplican sin modificar el original:

| Revisión | Decisión y motivo |
|---|---|
| «NULL» en agencia y empresa | Indicar «No aplica». Según los autores, no es un dato ausente. |
| País «NULL» (488) | Indicar «Sin información», sin atribuir un país inventado. |
| Niños ausentes (4) | Mantenerlos vacíos; una ausencia no es un cero. |
| Reservas sin huéspedes (180) | Cero adultos, niños y bebés: son incoherentes y se excluyen del análisis. |
| Precios incoherentes (2) | Un precio negativo y uno de 5.400 se excluyen del análisis de precio y del ingreso. |
| 622 salidas sin noches | Se cuentan por su estado de salida. No aportan noches ni ingresos. |
| Precio 0 (1.959) | Se conservan, pero no entran en las medias de precio. |
| Filas idénticas (31.994) | Se conservan: sin identificador de reserva no se puede confirmar que sean duplicados. Se repiten los cálculos principales sin ellas. |
| «Undefined» en comidas | Equivale a «SC» (sin comidas), según la documentación. |

Las revisiones están en [revision_registros.csv](datos/limpios/revision_registros.csv), [calidad_datos.csv](resultados/calidad_datos.csv) y [sensibilidad_filas_repetidas.csv](resultados/sensibilidad_filas_repetidas.csv).

## Cómo ejecutar el análisis

Abrir la carpeta en Visual Studio Code y ejecutar en la terminal:

```bash
python -m pip install -r requirements.txt
python scripts/00_extraer_originales.py
python scripts/01_preparar_datos.py
python scripts/02_revisar_datos.py
python scripts/03_analisis_descriptivo.py
python scripts/04_comparar_segmentos.py
python scripts/05_analisis_estadistico.py
python scripts/06_crear_graficos.py
python scripts/07_crear_dashboard.py
```

El paso 07 genera el panel principal. Para reconstruir también la hoja «Comparativa», cerrar el libro y ejecutar en PowerShell con Excel de escritorio en Windows:

```powershell
.\scripts\08_tablas_excel.ps1
```

La entrega ya incluye las dos vistas. «Comparativa» permite filtrar las reservas por hotel y periodo mediante segmentadores independientes. Las filas que suman ambos hoteles quedan fuera de la tabla dinámica para evitar contar dos veces las reservas.

Los scripts actualizan los resultados y conservan los datos originales.

## Dashboard

Abrir [Dashboard_hoteles.xlsx](dashboard/Dashboard_hoteles.xlsx) y cambiar las celdas amarillas de año, mes y hotel (hotel de ciudad, hotel resort o ambos). Cambian los seis indicadores (reservas, tasa de cancelación, estancias realizadas, noches vendidas, precio medio por noche e ingreso estimado), el top 10 de países del mes y el gráfico del año según los filtros. Debajo se comparan tres segmentos, tres tramos de antelación y los precios de los dos hoteles en el mes elegido. La lluvia y la temperatura se ponderan por reservas. Los dos últimos gráficos comparan la cancelación según la lluvia y la temperatura en Lisboa y Faro; usan todo el periodo y no cambian con los filtros.

La hoja «Datos mensuales» contiene los resúmenes que alimentan las fórmulas, y la hoja «Notas» las definiciones. El libro funciona sin ejecutar Python. Solo hay datos de julio de 2015 a agosto de 2017; los meses fuera de ese periodo aparecen como «Sin datos».

## Informe del análisis

Se cancela el **37,08 %** de las reservas: el 41,79 % en el hotel de ciudad y el 27,77 % en el resort. El precio medio por noche de las estancias realizadas es 108,04 en el hotel de ciudad y 97,61 en el resort; la fuente no indica la moneda.

El resort es muy estacional: en 2016 su precio por noche pasó de 46,46 en enero a 176,88 en agosto. El hotel de ciudad varía menos.

Portugal aporta el 27,97 % de las estancias, seguido de Reino Unido, Francia, España y Alemania. Las reservas de clientes de Portugal se cancelan en el 56,73 % de los casos.

Por segmento, los **grupos** cancelan el 61,11 % y las **reservas directas** solo el 15,37 %. La **antelación** es la variable más relacionada con la cancelación ("correlación de Spearman 0,32"): se cancela el 9,60 % de las reservas hechas con una semana o menos y el 67,65 % de las hechas con más de un año. Las reservas con peticiones especiales cancelan menos (correlación de -0,26).

**Atención a las filas idénticas:** si se retiran las repeticiones de la muestra analizada, la cancelación total baja al 27,52 %. Entre las reservas analizadas hay 31.980 repeticiones. Al retirarlas, Grupos baja del 61,11 % al 27,06 % y Agencia online pasa al primer puesto entre los segmentos identificados (35,38 %).

El precio medio de ambos hoteles es 103,12 por noche con tarifa válida. En Faro la cancelación fue del 32,34 % en fechas con temperatura media de al menos 20 °C y del 24,88 % en fechas más frescas. La temporada puede explicar parte de la diferencia. La cancelación puede producirse antes de conocer el tiempo que hará al llegar.

### Contrastes de hipótesis

Nivel de significación: 0,05. Con 119.210 reservas casi cualquier diferencia sale significativa, así que se indica también el tamaño del efecto.

| Hipótesis nula | Prueba | p-valor | Tamaño del efecto | ¿Se rechaza? |
|---|---|---|---|---|
| El tipo de hotel y la cancelación son independientes | Chi-cuadrado | < 0,001 | V de Cramér = 0,137 (pequeño) | Sí |
| La antelación se distribuye igual en canceladas y realizadas | Mann-Whitney | < 0,001 | Correlación biserial = 0,378 (moderado) | Sí |
| La lluvia y la cancelación son independientes en Lisboa | Chi-cuadrado | 0,219 | V = 0,004 | No |
| La lluvia y la cancelación son independientes en Faro | Chi-cuadrado | 0,142 | V = 0,007 | No |
| La temperatura y la cancelación son independientes en Lisboa | Chi-cuadrado | 0,070 | V = 0,006 | No |
| La temperatura y la cancelación son independientes en Faro | Chi-cuadrado | < 0,001 | V = 0,081 (muy pequeño) | Sí |

La diferencia más clara es la antelación: la mediana es de 113 días en las canceladas y de 45 en las realizadas. El tiempo del día de llegada apenas se relaciona con la cancelación. Sin las filas idénticas se rechazan las seis hipótesis, pero los efectos de la meteorología siguen siendo pequeños (V de 0,011 a 0,123). El detalle está en [contraste_hipotesis.csv](resultados/contraste_hipotesis.csv).

El [informe final](resultados/informe_final.txt) amplía los resultados y explica el método. Los siete gráficos muestran las [reservas mensuales](graficos/01_reservas_mensuales.png), el [precio mensual](graficos/02_precio_medio_mensual.png), los [países de origen](graficos/03_paises_origen.png), la [cancelación por segmento](graficos/04_cancelacion_segmentos.png), la [cancelación por antelación](graficos/05_cancelacion_antelacion.png), las [correlaciones](graficos/06_correlaciones_cancelacion.png) y la [meteorología](graficos/07_meteorologia.png).

## Limitaciones

- Faro es una referencia regional. Los valores diarios proceden de una cuadrícula meteorológica.
- Son dos hoteles de Portugal entre 2015 y 2017; no representan al sector hotelero.
- Las filas idénticas no se pueden confirmar como duplicados y cambian bastante las tasas.
- La fuente no indica la moneda. El ingreso es una estimación (precio medio por noches), no la facturación real.
- El 99,36 % de las reservas no reembolsables figura como cancelado, un resultado contrario a lo esperable y concentrado en filas idénticas. No se ha podido explicar.
- El código de país «CN» aparece junto a «CHN» (China) y no se ha unido.
- Se estudian asociaciones. Un p-valor bajo no demuestra una causa.
- Las pruebas suponen reservas independientes. Las filas idénticas y las reservas del mismo día, que comparten el mismo tiempo, pueden no serlo, por lo que los p-valores son orientativos.
