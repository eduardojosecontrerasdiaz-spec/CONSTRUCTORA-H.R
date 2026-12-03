/**
 * Utilidades para exportación de datos a Excel / CSV con compatibilidad UTF-8 completa
 * (incluye BOM \uFEFF para apertura nativa e inmediata en Microsoft Excel).
 */

export function exportToCSV(filename, headers, rows) {
  // Construir contenido CSV escapando comas y comillas
  const formatCell = (cell) => {
    if (cell === null || cell === undefined) return '""';
    const str = String(cell).replace(/"/g, '""');
    return `"${str}"`;
  };

  const headerLine = headers.map(formatCell).join(';');
  const dataLines = rows.map((row) => row.map(formatCell).join(';'));
  const csvContent = '\uFEFF' + [headerLine, ...dataLines].join('\r\n');

  const blob = new Blob([csvContent], { type: 'text/csv;charset=utf-8;' });
  const url = URL.createObjectURL(blob);
  const link = document.createElement('a');
  link.setAttribute('href', url);
  link.setAttribute('download', filename.endsWith('.csv') ? filename : `${filename}.csv`);
  document.body.appendChild(link);
  link.click();
  document.body.removeChild(link);
  URL.revokeObjectURL(url);
}

/**
 * Exporta un presupuesto o lista de partidas a formato Excel nativo (.xls) con estilos y formato de moneda
 */
export function exportToExcel(filename, title, headers, rows, total = null) {
  const xml = `<?xml version="1.0" encoding="UTF-8"?>
<?mso-application progid="Excel.Sheet"?>
<Workbook xmlns="urn:schemas-microsoft-com:office:spreadsheet"
 xmlns:o="urn:schemas-microsoft-com:office:office"
 xmlns:x="urn:schemas-microsoft-com:office:excel"
 xmlns:ss="urn:schemas-microsoft-com:office:spreadsheet"
 xmlns:html="http://www.w3.org/TR/REC-html40">
 <Styles>
  <Style ss:ID="Default" ss:Name="Normal">
   <Alignment ss:Vertical="Center"/>
   <Font ss:FontName="Calibri" ss:Size="11" ss:Color="#000000"/>
  </Style>
  <Style ss:ID="HeaderTitle">
   <Font ss:FontName="Calibri" ss:Size="13" ss:Bold="1" ss:Color="#FFFFFF"/>
   <Interior ss:Color="#0F172A" ss:Pattern="Solid"/>
   <Alignment ss:Horizontal="Left" ss:Vertical="Center"/>
  </Style>
  <Style ss:ID="ColHeader">
   <Font ss:FontName="Calibri" ss:Size="11" ss:Bold="1" ss:Color="#FFFFFF"/>
   <Interior ss:Color="#2D5A33" ss:Pattern="Solid"/>
   <Alignment ss:Horizontal="Center" ss:Vertical="Center"/>
  </Style>
  <Style ss:ID="DataCell">
   <Alignment ss:Vertical="Center"/>
  </Style>
  <Style ss:ID="CurrencyCell">
   <Alignment ss:Horizontal="Right" ss:Vertical="Center"/>
   <NumberFormat ss:Format="$#,##0"/>
  </Style>
  <Style ss:ID="NumberCell">
   <Alignment ss:Horizontal="Center" ss:Vertical="Center"/>
   <NumberFormat ss:Format="#,##0.00"/>
  </Style>
  <Style ss:ID="TotalCell">
   <Font ss:FontName="Calibri" ss:Size="12" ss:Bold="1" ss:Color="#0F172A"/>
   <Interior ss:Color="#F1F5F9" ss:Pattern="Solid"/>
   <Alignment ss:Horizontal="Right" ss:Vertical="Center"/>
   <NumberFormat ss:Format="$#,##0"/>
  </Style>
 </Styles>
 <Worksheet ss:Name="Presupuesto">
  <Table>
   <Column ss:Width="240"/>
   <Column ss:Width="80"/>
   <Column ss:Width="110"/>
   <Column ss:Width="120"/>
   <Column ss:Width="140"/>
   <Row ss:Height="26">
    <Cell ss:MergeAcross="${headers.length - 1}" ss:StyleID="HeaderTitle">
     <Data ss:Type="String"> CONSTRUINDUSTRIA H.R. — ${title}</Data>
    </Cell>
   </Row>
   <Row ss:Height="22">
    ${headers.map((h) => `<Cell ss:StyleID="ColHeader"><Data ss:Type="String">${h}</Data></Cell>`).join('')}
   </Row>
   ${rows.map((row) => `
   <Row ss:Height="19">
    ${row.map((val, i) => {
      const num = Number(val);
      const isNum = !isNaN(num) && val !== '' && val !== null;
      const isCurr = i === 2 || i === 3;
      if (isCurr && isNum) {
        return `<Cell ss:StyleID="CurrencyCell"><Data ss:Type="Number">${num}</Data></Cell>`;
      }
      if (isNum && i === 1) {
        return `<Cell ss:StyleID="NumberCell"><Data ss:Type="Number">${num}</Data></Cell>`;
      }
      return `<Cell ss:StyleID="DataCell"><Data ss:Type="String">${String(val ?? '')}</Data></Cell>`;
    }).join('')}
   </Row>`).join('')}
   ${total !== null ? `
   <Row ss:Height="24">
    <Cell ss:MergeAcross="${headers.length - 2}" ss:StyleID="TotalCell"><Data ss:Type="String">MONTO TOTAL ESTIMADO (COP):</Data></Cell>
    <Cell ss:StyleID="TotalCell"><Data ss:Type="Number">${Number(total)}</Data></Cell>
   </Row>` : ''}
  </Table>
 </Worksheet>
</Workbook>`;

  const blob = new Blob([xml], { type: 'application/vnd.ms-excel;charset=utf-8;' });
  const url = URL.createObjectURL(blob);
  const link = document.createElement('a');
  link.setAttribute('href', url);
  link.setAttribute('download', filename.endsWith('.xls') ? filename : `${filename}.xls`);
  document.body.appendChild(link);
  link.click();
  document.body.removeChild(link);
  URL.revokeObjectURL(url);
}
