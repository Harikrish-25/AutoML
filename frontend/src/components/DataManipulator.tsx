import { useState } from 'react'
import { Trash2, Download, AlertCircle } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { datasetApiWithRows } from '@/services/api'

interface DatasetManipulatorProps {
  datasetId: string
  totalRows: number
}

export default function DatasetManipulator({ datasetId, totalRows }: DatasetManipulatorProps) {
  const [rowsToRemove, setRowsToRemove] = useState<number>(10)
  const [fromBeginning, setFromBeginning] = useState(false)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const handleRemoveRows = async () => {
    if (rowsToRemove <= 0 || rowsToRemove >= totalRows) {
      setError(`Please enter a value between 1 and ${totalRows - 1}`)
      return
    }

    setError(null)
    setLoading(true)

    try {
      const blob = await datasetApiWithRows.removeRows(datasetId, rowsToRemove, fromBeginning)
      const url = window.URL.createObjectURL(blob)
      const a = document.createElement('a')
      a.href = url
      a.download = `modified_data.csv`
      document.body.appendChild(a)
      a.click()
      document.body.removeChild(a)
      window.URL.revokeObjectURL(url)
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to remove rows')
    } finally {
      setLoading(false)
    }
  }

  return (
    <Card className="w-full">
      <CardHeader className="pb-3">
        <CardTitle className="flex items-center gap-2 text-lg">
          <Trash2 className="h-5 w-5 text-red-500" />
          Remove Rows
        </CardTitle>
      </CardHeader>
      <CardContent className="space-y-4">
        <div className="p-3 bg-muted/50 rounded-lg">
          <p className="text-sm text-muted-foreground">
            Current dataset has <span className="font-semibold text-foreground">{totalRows}</span> rows
          </p>
        </div>

        <div className="space-y-2">
          <label className="text-sm font-medium text-foreground">Rows to remove</label>
          <Input
            type="number"
            min={1}
            max={totalRows - 1}
            value={rowsToRemove}
            onChange={(e) => setRowsToRemove(parseInt(e.target.value) || 0)}
            className="h-10"
          />
        </div>

        <div className="flex items-center gap-2">
          <input
            type="checkbox"
            id="fromBeginning"
            checked={fromBeginning}
            onChange={(e) => setFromBeginning(e.target.checked)}
            className="w-4 h-4"
          />
          <label htmlFor="fromBeginning" className="text-sm text-foreground">
            Remove from beginning (instead of end)
          </label>
        </div>

        {error && (
          <div className="p-3 bg-red-50 border border-red-200 rounded-lg flex items-center gap-2 text-red-700">
            <AlertCircle className="h-4 w-4" />
            <span className="text-sm">{error}</span>
          </div>
        )}

        <Button
          onClick={handleRemoveRows}
          disabled={loading || rowsToRemove <= 0}
          variant="outline"
          className="w-full"
        >
          {loading ? (
            <>
              <svg className="animate-spin h-4 w-4 mr-2" viewBox="0 0 24 24">
                <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" fill="none" />
                <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z" />
              </svg>
              Processing...
            </>
          ) : (
            <>
              <Download className="h-4 w-4 mr-2" />
              Remove & Download CSV
            </>
          )}
        </Button>
      </CardContent>
    </Card>
  )
}