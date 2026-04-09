import { FileSpreadsheet } from 'lucide-react'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { DatasetPreview } from '@/services/api'

interface DataPreviewProps {
  preview: DatasetPreview
}

export default function DataPreview({ preview }: DataPreviewProps) {
  return (
    <Card className="w-full">
      <CardHeader>
        <CardTitle className="flex items-center gap-2">
          <FileSpreadsheet className="h-5 w-5 text-primary" />
          Data Preview
          <span className="text-sm font-normal text-gray-500 ml-2">
            ({preview.total_rows.toLocaleString()} rows, {preview.total_columns} columns)
          </span>
        </CardTitle>
      </CardHeader>
      <CardContent>
        <div className="overflow-x-auto">
          <table className="w-full text-sm border-collapse">
            <thead>
              <tr className="bg-gray-50">
                {preview.columns.map((col) => (
                  <th
                    key={col.name}
                    className="text-left py-2 px-3 border-b font-medium text-gray-700"
                  >
                    <div className="flex flex-col">
                      <span className="text-sm">{col.name}</span>
                      <span className="text-xs text-gray-400 font-normal">
                        {col.dtype} {col.missing_values > 0 && `(${col.missing_values} null)`}
                      </span>
                    </div>
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {preview.rows.map((row, rowIndex) => (
                <tr key={rowIndex} className="hover:bg-gray-50">
                  {preview.columns.map((col) => (
                    <td key={col.name} className="py-2 px-3 border-b text-gray-600">
                      {row[col.name] !== null && row[col.name] !== undefined
                        ? String(row[col.name])
                        : <span className="text-gray-400 italic">null</span>}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        <div className="mt-4 flex flex-wrap gap-4 text-sm text-gray-600">
          <div>
            <span className="font-medium">Total Rows:</span> {preview.total_rows.toLocaleString()}
          </div>
          <div>
            <span className="font-medium">Total Columns:</span> {preview.total_columns}
          </div>
          <div>
            <span className="font-medium">Numeric Columns:</span>{' '}
            {preview.columns.filter((c) => c.dtype.includes('int') || c.dtype.includes('float')).length}
          </div>
          <div>
            <span className="font-medium">Categorical Columns:</span>{' '}
            {preview.columns.filter((c) => c.dtype === 'object').length}
          </div>
        </div>
      </CardContent>
    </Card>
  )
}
