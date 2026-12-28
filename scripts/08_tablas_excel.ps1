$ErrorActionPreference = 'Stop'
$ruta = Join-Path (Split-Path $PSScriptRoot) 'dashboard\Dashboard_hoteles.xlsx'
$excel = New-Object -ComObject Excel.Application
$excel.Visible = $false
$excel.DisplayAlerts = $false
try {
    $libro = $excel.Workbooks.Open($ruta)
    if ($libro.ReadOnly) { throw 'Cierra el libro antes de actualizarlo.' }
    if ($libro.Sheets.Count -ne 3) { throw 'Ejecuta primero el paso 07.' }
    $datos = $libro.Worksheets.Item('Datos mensuales')
    $hoja = $libro.Worksheets.Add([Type]::Missing, $libro.Worksheets.Item(3))
    $hoja.Name = 'Comparativa'
    $hoja.Range('A1').Value2 = 'Reservas por hotel y mes'
    $hoja.Range('A1').Font.Bold = $true
    $hoja.Range('A2').Value2 = 'Filtros propios de esta hoja. Los totales suman los dos hoteles.'
    # Las filas 2 a 27 ya suman ambos hoteles. Solo usamos los registros individuales.
    $hoja.Range('N1:R1').Value2 = $datos.Range('B1:F1').Value2
    $hoja.Range('N2:R53').Value2 = $datos.Range('B28:F79').Value2
    $cache = $libro.PivotCaches().Create(1, 'Comparativa!R1C14:R53C18', 6)
    $tabla = $cache.CreatePivotTable($hoja.Range('A5'), 'ReservasMes')
    $tabla.PivotFields('Periodo').Orientation = 1
    $tabla.PivotFields('Hotel').Orientation = 2
    [void]$tabla.AddDataField($tabla.PivotFields('Reservas'), 'Total reservas', -4157)
    $hoja.Columns.Item('A:E').ColumnWidth = 19
    $hoja.Columns.Item('N:R').Hidden = $true
    foreach ($campo in @('Hotel','Periodo')) {
        $filtro = $libro.SlicerCaches.Add($tabla, $campo)
        $pos = if ($campo -eq 'Hotel') { 60 } else { 190 }
        [void]$filtro.Slicers.Add($hoja, [Type]::Missing, "Filtro$campo", $campo, $pos, 570, 180, 125)
    }
    if ($tabla.GetPivotData('Total reservas').Value2 -ne 119210) { throw 'Revisar total' }
    $libro.Worksheets.Item('Dashboard').Activate()
    $excel.CalculateFullRebuild()
    $libro.Save()
    Write-Output 'Comparativa guardada'
} finally {
    if ($libro) { $libro.Close($false) }
    $excel.Quit()
}
