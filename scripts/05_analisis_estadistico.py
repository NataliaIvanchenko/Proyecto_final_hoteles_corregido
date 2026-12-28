from pathlib import Path
import pandas as pd
from scipy.stats import chi2_contingency, mannwhitneyu

# 1. Leer las reservas incluidas en el análisis.
carpeta = Path(__file__).resolve().parent.parent
datos = pd.read_csv(carpeta / 'datos/limpios/reservas_hoteles_2015_2017.zip')
datos = datos[datos['incluida_analisis']].copy()
datos['cancelada_num'] = datos['cancelada'].astype(int)
salida = carpeta / 'resultados'

# 2. Correlación de Spearman de cada variable con la cancelación (0 = no, 1 = sí).
# Compara el orden de los valores y va de -1 a 1. Es adecuada porque la antelación
# y otras variables tienen valores extremos y distribuciones muy asimétricas.
# El precio se toma de todas las reservas con un precio coherente (de 0 a 1.000),
# porque las canceladas también tienen precio registrado.
variables = {
    'antelacion_dias': 'Antelación de la reserva (días)',
    'peticiones_especiales': 'Peticiones especiales',
    'cambios_reserva': 'Cambios en la reserva',
    'plazas_parking': 'Plazas de parking solicitadas',
    'cancelaciones_previas': 'Cancelaciones previas del cliente',
    'precio_medio_noche': 'Precio medio por noche',
    'noches': 'Noches reservadas',
    'cliente_repetidor': 'Cliente repetidor',
}
precio_coherente = datos['precio_medio_noche'].between(0, 1000)
resultados = []
for columna, nombre in variables.items():
    base = datos[precio_coherente] if columna == 'precio_medio_noche' else datos
    pares = base[[columna, 'cancelada_num']].dropna()
    rangos = pares.rank()  # Spearman = correlación de los rangos (empates promediados)
    correlacion = rangos[columna].corr(rangos['cancelada_num'])
    resultados.append({'variable': nombre, 'columna': columna, 'numero_reservas': len(pares),
                       'correlacion_spearman': correlacion})
correlaciones = pd.DataFrame(resultados).sort_values('correlacion_spearman')

# 3. Prueba de sensibilidad: las mismas correlaciones sin las filas idénticas.
sin_repetidas = datos[~datos['fila_repetida']]
sensibles = []
for columna in variables:
    base = sin_repetidas
    if columna == 'precio_medio_noche':
        base = base[base['precio_medio_noche'].between(0, 1000)]
    rangos = base[[columna, 'cancelada_num']].dropna().rank()
    sensibles.append(rangos[columna].corr(rangos['cancelada_num']))
correlaciones['correlacion_sin_filas_identicas'] = pd.Series(
    sensibles, index=range(len(variables))).reindex(correlaciones.index)

# 4. Tasa de cancelación por tramos de antelación, para ver la relación en porcentajes.
tramos = [-1, 7, 30, 90, 180, 365, datos['antelacion_dias'].max()]
etiquetas = ['0-7 días', '8-30 días', '31-90 días', '91-180 días', '181-365 días', 'Más de 365 días']
datos['tramo_antelacion'] = pd.cut(datos['antelacion_dias'], bins=tramos, labels=etiquetas)
por_antelacion = datos.groupby(['tramo_antelacion', 'hotel'], observed=True).agg(
    reservas=('id_fila', 'size'), tasa_cancelacion_pct=('cancelada', 'mean')).reset_index()
por_antelacion['tasa_cancelacion_pct'] *= 100
total_tramos = datos.groupby('tramo_antelacion', observed=True).agg(
    reservas=('id_fila', 'size'), tasa_cancelacion_pct=('cancelada', 'mean')).reset_index()
total_tramos['tasa_cancelacion_pct'] *= 100
total_tramos['hotel'] = 'Ambos hoteles'
por_antelacion = pd.concat([por_antelacion, total_tramos], ignore_index=True)

# 5. Cancelación según peticiones especiales.
por_peticiones = datos.groupby('peticiones_especiales').agg(
    reservas=('id_fila', 'size'), tasa_cancelacion_pct=('cancelada', 'mean')).reset_index()
por_peticiones['tasa_cancelacion_pct'] *= 100

assert correlaciones['correlacion_spearman'].between(-1, 1).all()
assert total_tramos['reservas'].sum() == len(datos)
correlaciones.to_csv(salida / 'correlaciones_cancelacion.csv', index=False, encoding='utf-8-sig')
por_antelacion.to_csv(salida / 'cancelacion_por_antelacion.csv', index=False, encoding='utf-8-sig')
por_peticiones.to_csv(salida / 'cancelacion_por_peticiones.csv', index=False, encoding='utf-8-sig')

print(correlaciones.to_string(index=False, float_format='%.4f'))
print()
print(por_antelacion.to_string(index=False, float_format='%.2f'))
print()
print(por_peticiones.to_string(index=False, float_format='%.2f'))

# Comparar las tasas con y sin filas repetidas.
tablas = []
for version, base in [('Todas', datos), ('Sin repetidas', datos[~datos['fila_repetida']])]:
    deposito = base[base['deposito'] == 'No reembolsable']
    for nombre, grupo in [('Todos', base), ('No reembolsable', deposito)]:
        tabla = grupo.groupby('segmento')['cancelada'].agg(['size', 'mean'])
        tabla.loc['Total'] = [len(grupo), grupo['cancelada'].mean()]
        tabla.columns = ['reservas', 'tasa_cancelacion']
        tabla['version'] = version
        tabla['deposito'] = nombre
        tablas.append(tabla)
pd.concat(tablas).to_csv(salida / 'sensibilidad_segmentos.csv', encoding='utf-8-sig')

# Tiempo en la fecha prevista de llegada. Cada fila cuenta como una reserva.
datos['lluvia'] = (datos['precipitacion_mm'] >= 1).map({True: '1 mm o más', False: 'Menos de 1 mm'})
datos['temperatura'] = (datos['temperatura_c'] >= 20).map({True: '20 °C o más', False: 'Menos de 20 °C'})
for variable in ['lluvia', 'temperatura']:
    resumen = datos.groupby(['zona_clima', variable]).agg(
        reservas=('id_fila', 'size'), dias=('fecha_llegada', 'nunique'),
        tasa_cancelacion=('cancelada', 'mean'))
    assert resumen['reservas'].sum() == len(datos)
    resumen.to_csv(salida / f'cancelacion_por_{variable}.csv', encoding='utf-8-sig')

# 6. Contrastes de hipótesis (nivel de significación: 0,05).
# Con tantas reservas casi cualquier diferencia sale significativa, así que
# cada p-valor se acompaña del tamaño del efecto.
def texto_p(p):
    return '< 0,001' if p < 0.001 else f'{p:.3f}'.replace('.', ',')


def chi_cuadrado(base, columna, pregunta, ambito, version):
    """H0: la columna y la cancelación son independientes. Efecto: V de Cramér."""
    tabla = pd.crosstab(base[columna], base['cancelada'])
    chi2, p, _, _ = chi2_contingency(tabla, correction=False)
    tasas = base.groupby(columna)['cancelada'].mean() * 100
    # En una tabla de 2 x 2, V de Cramér = raíz de (chi-cuadrado / n).
    return {'pregunta': pregunta, 'ambito': ambito, 'version': version,
            'prueba': 'Chi-cuadrado', 'reservas': len(base),
            'grupo_1': tasas.index[0], 'valor_1': tasas.iloc[0],
            'grupo_2': tasas.index[1], 'valor_2': tasas.iloc[1],
            'unidad': '% de cancelación', 'estadistico': chi2, 'p_valor': texto_p(p),
            'medida_efecto': 'V de Cramér', 'tamano_efecto': (chi2 / len(base)) ** 0.5,
            'rechaza_h0': 'Sí' if p < 0.05 else 'No'}


def mann_whitney(base, version):
    """H0: la antelación se distribuye igual en canceladas y realizadas."""
    canceladas = base.loc[base['cancelada'], 'antelacion_dias']
    realizadas = base.loc[~base['cancelada'], 'antelacion_dias']
    u, p = mannwhitneyu(canceladas, realizadas, alternative='two-sided')
    # Correlación biserial por rangos: de -1 a 1. Positiva = más antelación en canceladas.
    efecto = 2 * u / (len(canceladas) * len(realizadas)) - 1
    return {'pregunta': 'Antelación y cancelación', 'ambito': 'Ambos hoteles', 'version': version,
            'prueba': 'Mann-Whitney', 'reservas': len(base),
            'grupo_1': 'Canceladas', 'valor_1': canceladas.median(),
            'grupo_2': 'Realizadas', 'valor_2': realizadas.median(),
            'unidad': 'mediana en días', 'estadistico': u, 'p_valor': texto_p(p),
            'medida_efecto': 'Correlación biserial por rangos', 'tamano_efecto': efecto,
            'rechaza_h0': 'Sí' if p < 0.05 else 'No'}


contrastes = []
for version, base in [('Todas', datos), ('Sin repetidas', datos[~datos['fila_repetida']])]:
    contrastes.append(chi_cuadrado(base, 'hotel', 'Tipo de hotel y cancelación', 'Ambos hoteles', version))
    contrastes.append(mann_whitney(base, version))
    # Segunda fuente: ¿cambia la cancelación según el tiempo del día de llegada?
    for zona in ['Lisboa', 'Faro']:
        parte = base[base['zona_clima'] == zona]
        contrastes.append(chi_cuadrado(parte, 'lluvia', 'Lluvia y cancelación', zona, version))
        contrastes.append(chi_cuadrado(parte, 'temperatura', 'Temperatura y cancelación', zona, version))
contrastes = pd.DataFrame(contrastes)
assert contrastes['tamano_efecto'].abs().le(1).all()
contrastes.to_csv(salida / 'contraste_hipotesis.csv', index=False, encoding='utf-8-sig')

print('\nContrastes de hipótesis:')
print(contrastes[['pregunta', 'ambito', 'version', 'estadistico', 'p_valor',
                  'tamano_efecto', 'rechaza_h0']].to_string(index=False, float_format='%.4f'))
