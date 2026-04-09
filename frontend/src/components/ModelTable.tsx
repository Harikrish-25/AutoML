import { CheckCircle2, XCircle } from 'lucide-react'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { ModelResult, ModelMetrics } from '@/services/api'
import { cn } from '@/lib/utils'

interface ModelTableProps {
  results: ModelResult[]
  bestModel: string
  taskType: 'classification' | 'regression'
}

export default function ModelTable({ results, bestModel, taskType }: ModelTableProps) {
  const formatMetric = (value: number | undefined, decimals = 4) => {
    if (value === undefined) return '-'
    return value.toFixed(decimals)
  }

  const getPrimaryMetric = (metrics: ModelMetrics) => {
    if (taskType === 'classification') {
      return metrics.accuracy ?? metrics.f1_score ?? 0
    }
    return metrics.r2_score ?? (1 / (metrics.rmse ?? 1))
  }

  const sortedResults = [...results].sort((a, b) => {
    return getPrimaryMetric(b.metrics) - getPrimaryMetric(a.metrics)
  })

  return (
    <Card className="w-full">
      <CardHeader>
        <CardTitle>Model Comparison</CardTitle>
      </CardHeader>
      <CardContent>
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b">
                <th className="text-left py-3 px-4 font-medium">Model</th>
                <th className="text-right py-3 px-4 font-medium">
                  {taskType === 'classification' ? 'Accuracy' : 'R² Score'}
                </th>
                {taskType === 'classification' ? (
                  <>
                    <th className="text-right py-3 px-4 font-medium">F1 Score</th>
                    <th className="text-right py-3 px-4 font-medium">Precision</th>
                    <th className="text-right py-3 px-4 font-medium">Recall</th>
                  </>
                ) : (
                  <>
                    <th className="text-right py-3 px-4 font-medium">RMSE</th>
                    <th className="text-right py-3 px-4 font-medium">MAE</th>
                  </>
                )}
                <th className="text-right py-3 px-4 font-medium">Time (s)</th>
                <th className="text-center py-3 px-4 font-medium">Status</th>
              </tr>
            </thead>
            <tbody>
              {sortedResults.map((result) => {
                const isBest = result.model_name === bestModel
                return (
                  <tr
                    key={result.model_name}
                    className={cn(
                      'border-b transition-colors',
                      isBest ? 'bg-primary/5' : 'hover:bg-gray-50'
                    )}
                  >
                    <td className="py-3 px-4 font-medium">
                      {result.model_name.replace('_', ' ').replace(/\b\w/g, (l) => l.toUpperCase())}
                    </td>
                    <td className="text-right py-3 px-4">
                      {taskType === 'classification'
                        ? formatMetric(result.metrics.accuracy, 4)
                        : formatMetric(result.metrics.r2_score, 4)}
                    </td>
                    {taskType === 'classification' ? (
                      <>
                        <td className="text-right py-3 px-4">{formatMetric(result.metrics.f1_score)}</td>
                        <td className="text-right py-3 px-4">{formatMetric(result.metrics.precision)}</td>
                        <td className="text-right py-3 px-4">{formatMetric(result.metrics.recall)}</td>
                      </>
                    ) : (
                      <>
                        <td className="text-right py-3 px-4">{formatMetric(result.metrics.rmse, 4)}</td>
                        <td className="text-right py-3 px-4">{formatMetric(result.metrics.mae, 4)}</td>
                      </>
                    )}
                    <td className="text-right py-3 px-4">{result.training_time.toFixed(2)}</td>
                    <td className="text-center py-3 px-4">
                      {isBest ? (
                        <CheckCircle2 className="h-5 w-5 text-green-500 mx-auto" />
                      ) : (
                        <XCircle className="h-5 w-5 text-gray-300 mx-auto" />
                      )}
                    </td>
                  </tr>
                )
              })}
            </tbody>
          </table>
        </div>
      </CardContent>
    </Card>
  )
}
