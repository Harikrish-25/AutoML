import { useEffect, useState } from 'react'
import { Terminal, ChevronDown, ChevronUp } from 'lucide-react'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { cn } from '@/lib/utils'

interface TrainingLogsProps {
  logs: string[]
  isRunning?: boolean
}

export default function TrainingLogs({ logs, isRunning }: TrainingLogsProps) {
  const [isExpanded, setIsExpanded] = useState(true)
  const [autoScroll, setAutoScroll] = useState(true)

  useEffect(() => {
    if (autoScroll) {
      const container = document.getElementById('logs-container')
      if (container) {
        container.scrollTop = container.scrollHeight
      }
    }
  }, [logs, autoScroll])

  return (
    <Card className="w-full">
      <CardHeader className="flex flex-row items-center justify-between">
        <CardTitle className="flex items-center gap-2">
          <Terminal className="h-5 w-5 text-primary" />
          Training Logs
          {isRunning && (
            <span className="ml-2 flex h-2 w-2">
              <span className="animate-ping absolute inline-flex h-2 w-2 rounded-full bg-primary opacity-75"></span>
              <span className="relative inline-flex rounded-full h-2 w-2 bg-primary"></span>
            </span>
          )}
        </CardTitle>
        <div className="flex items-center gap-2">
          <label className="flex items-center gap-2 text-sm text-gray-600">
            <input
              type="checkbox"
              checked={autoScroll}
              onChange={(e) => setAutoScroll(e.target.checked)}
              className="rounded"
            />
            Auto-scroll
          </label>
          <Button
            variant="ghost"
            size="sm"
            onClick={() => setIsExpanded(!isExpanded)}
          >
            {isExpanded ? <ChevronUp className="h-4 w-4" /> : <ChevronDown className="h-4 w-4" />}
          </Button>
        </div>
      </CardHeader>
      {isExpanded && (
        <CardContent>
          <div
            id="logs-container"
            className="bg-gray-900 rounded-lg p-4 h-[200px] overflow-y-auto font-mono text-sm"
          >
            {logs.length === 0 ? (
              <p className="text-gray-500 italic">Waiting for training to start...</p>
            ) : (
              logs.map((log, index) => (
                <div
                  key={index}
                  className={cn(
                    'py-0.5',
                    log.includes('Error') || log.includes('error') ? 'text-red-400' :
                    log.includes('completed') || log.includes('success') ? 'text-green-400' :
                    log.includes('Training') ? 'text-blue-400' :
                    'text-gray-300'
                  )}
                >
                  {log}
                </div>
              ))
            )}
            {isRunning && (
              <span className="inline-block w-2 h-4 bg-primary animate-pulse ml-1" />
            )}
          </div>
        </CardContent>
      )}
    </Card>
  )
}
