import { useState, useCallback, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import { 
  Brain, LogOut, Download, TestTube, 
  CheckCircle, XCircle, Loader2, BarChart3,
  AlertTriangle, Info, FileText
} from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Progress } from '@/components/ui/progress'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import DatasetUpload from '@/components/Upload'
import PromptInput from '@/components/PromptInput'
import DataPreview from '@/components/DataPreview'
import ModelTable from '@/components/ModelTable'
import FeatureChart from '@/components/FeatureChart'
import TrainingLogs from '@/components/TrainingLogs'
import MetricCard from '@/components/MetricsCard'
import DatasetManipulator from '@/components/DataManipulator'
import { trainingApi, modelApi, DatasetInfo, TrainingStatus } from '@/services/api'
import ThemeToggle from '@/components/ThemeToggle'

export default function Dashboard() {
  const navigate = useNavigate()
  const [dataset, setDataset] = useState<DatasetInfo | null>(null)
  const [trainingStatus, setTrainingStatus] = useState<TrainingStatus | null>(null)
  const [isTraining, setIsTraining] = useState(false)
  const [trainedModels, setTrainedModels] = useState<{ id: string; best_model: string }[]>([])
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    const loadModels = async () => {
      try {
        const models = await modelApi.list()
        setTrainedModels(models.map(m => ({ id: m.id, best_model: m.best_model })))
      } catch (err) {
        console.error('Failed to load models:', err)
      }
    }
    loadModels()
  }, [])

  const logout = () => {
    localStorage.removeItem('token')
    navigate('/login')
  }

  const handleUploadComplete = (uploadedDataset: DatasetInfo) => {
    setDataset(uploadedDataset)
    setTrainingStatus(null)
    setError(null)
  }

  const handleStartTraining = async (prompt: string) => {
    if (!dataset) return

    setError(null)
    setIsTraining(true)
    setTrainingStatus({
      job_id: '',
      status: 'pending',
      progress: 0,
      logs: ['Starting training job...'],
      all_results: [],
      llm_used: false,
    })

    console.log('Starting training with dataset:', dataset.id, 'prompt:', prompt)

    try {
      const response = await trainingApi.start(dataset.id, prompt)
      console.log('Training started, job_id:', response.job_id)
      
      const pollStatus = async () => {
        try {
          console.log('Polling status for job:', response.job_id)
          const status = await trainingApi.getStatus(response.job_id)
          console.log('Status received:', status.status, 'progress:', status.progress)
          setTrainingStatus(status)

          if (status.status === 'completed') {
            console.log('Training completed! Best model:', status.best_model?.model_name)
            setIsTraining(false)
            setTrainedModels((prev) => [...prev, { 
              id: response.job_id, 
              best_model: status.best_model?.model_name || 'unknown' 
            }])
          } else if (status.status === 'failed') {
            console.log('Training failed:', status.logs)
            setIsTraining(false)
            const lastLog = status.logs?.[status.logs.length - 1] || 'Unknown error'
            setError(`Training failed: ${lastLog}`)
          } else {
            console.log('Continuing polling, status:', status.status)
            setTimeout(pollStatus, 2000)
          }
        } catch (err) {
          console.error('Error polling status:', err)
          setIsTraining(false)
          setError('Failed to get training status')
        }
      }

      pollStatus()
    } catch (err: any) {
      console.error('Training start failed:', err)
      setIsTraining(false)
      setError(err.response?.data?.detail || err.message || 'Failed to start training')
      setTrainingStatus((prev) => prev ? {
        ...prev,
        status: 'failed',
        logs: [...prev.logs, `Error: ${err.message}`]
      } : null)
    }
  }

  const handleDownload = async (modelId: string) => {
    try {
      const blob = await modelApi.download(modelId)
      const url = window.URL.createObjectURL(blob)
      const a = document.createElement('a')
      a.href = url
      a.download = `promptml_model_${modelId.slice(0, 8)}.zip`
      document.body.appendChild(a)
      a.click()
      document.body.removeChild(a)
      window.URL.revokeObjectURL(url)
    } catch (error) {
      console.error('Download failed:', error)
      setError('Failed to download model')
    }
  }

  const getBestMetrics = useCallback(() => {
    if (!trainingStatus?.best_model) return null
    return trainingStatus.best_model.metrics
  }, [trainingStatus])

  const getTaskType = useCallback(() => {
    return trainingStatus?.config_used?.task_type || 'classification'
  }, [trainingStatus])

  return (
    <div className="min-h-screen">
      <header className="sticky top-0 z-50 bg-background/80 backdrop-blur-xl border-b">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-4 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 bg-gradient-to-br from-blue-500 to-violet-500 rounded-xl flex items-center justify-center shadow-lg shadow-blue-500/20">
              <Brain className="h-5 w-5 text-white" />
            </div>
            <div>
              <h1 className="text-xl font-bold gradient-text">PromptML</h1>
              <p className="text-xs text-muted-foreground">AutoML Platform</p>
            </div>
          </div>
          <div className="flex items-center gap-3">
            <ThemeToggle />
            <Button 
              variant="ghost" 
              size="sm"
              onClick={logout}
              className="text-muted-foreground hover:text-foreground"
            >
              <LogOut className="h-4 w-4 mr-2" />
              Logout
            </Button>
          </div>
        </div>
      </header>

      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-8">
        {error && (
          <div className="p-4 bg-red-50 dark:bg-red-900/20 border border-red-200 dark:border-red-800 rounded-xl flex items-center gap-3 text-red-600 dark:text-red-400">
            <AlertTriangle className="h-5 w-5 flex-shrink-0" />
            <span>{error}</span>
            <Button variant="ghost" size="sm" onClick={() => setError(null)} className="ml-auto">
              Dismiss
            </Button>
          </div>
        )}

        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 animate-fade-in">
          <DatasetUpload onUploadComplete={handleUploadComplete} />
          
          {dataset && (
            <PromptInput 
              onSubmit={handleStartTraining}
              disabled={isTraining}
            />
          )}
          
          {!dataset && (
            <Card className="w-full">
              <CardHeader className="pb-3">
                <CardTitle className="flex items-center gap-2 text-lg">
                  <div className="p-2 bg-muted rounded-lg">
                    <Info className="h-5 w-5 text-muted-foreground" />
                  </div>
                  Get Started
                </CardTitle>
              </CardHeader>
              <CardContent>
                <div className="space-y-3 text-sm text-muted-foreground">
                  <p>1. Upload your CSV dataset with a target column</p>
                  <p>2. Describe what you want to predict</p>
                  <p>3. Click "Train Model" and we'll find the best model for you</p>
                </div>
              </CardContent>
            </Card>
          )}
        </div>

        {dataset && (
          <>
            <DataPreview preview={dataset.preview} />
            <DatasetManipulator 
              datasetId={dataset.id} 
              totalRows={dataset.preview.total_rows} 
            />
          </>
        )}

        {isTraining && trainingStatus && (
          <div className="space-y-4 animate-slide-up">
            <Card className="border-primary/20">
              <CardHeader className="pb-3">
                <CardTitle className="flex items-center gap-3 text-lg">
                  {trainingStatus.status === 'training' && (
                    <div className="p-2 bg-blue-100 dark:bg-blue-900/30 rounded-lg">
                      <Loader2 className="h-5 w-5 animate-spin text-blue-600 dark:text-blue-400" />
                    </div>
                  )}
                  {trainingStatus.status === 'pending' && (
                    <div className="p-2 bg-yellow-100 dark:bg-yellow-900/30 rounded-lg">
                      <Loader2 className="h-5 w-5 animate-spin text-yellow-600 dark:text-yellow-400" />
                    </div>
                  )}
                  {trainingStatus.status === 'completed' && (
                    <div className="p-2 bg-green-100 dark:bg-green-900/30 rounded-lg">
                      <CheckCircle className="h-5 w-5 text-green-600 dark:text-green-400" />
                    </div>
                  )}
                  {trainingStatus.status === 'failed' && (
                    <div className="p-2 bg-red-100 dark:bg-red-900/30 rounded-lg">
                      <XCircle className="h-5 w-5 text-red-600 dark:text-red-400" />
                    </div>
                  )}
                  Training Progress
                </CardTitle>
              </CardHeader>
              <CardContent>
                <div className="space-y-4">
                  <Progress 
                    value={trainingStatus.progress * 100} 
                    className="h-2.5"
                  />
                  <div className="flex items-center justify-between text-sm">
                    <span className={`status-badge ${trainingStatus.status === 'training' ? 'status-training' : trainingStatus.status === 'completed' ? 'status-completed' : trainingStatus.status === 'failed' ? 'status-failed' : 'status-pending'}`}>
                      {trainingStatus.status}
                    </span>
                    <span className="text-muted-foreground font-medium">
                      {Math.round(trainingStatus.progress * 100)}%
                    </span>
                  </div>
                  {trainingStatus.current_model && (
                    <p className="text-sm text-blue-600 dark:text-blue-400 font-medium animate-pulse">
                      Training: {trainingStatus.current_model}
                    </p>
                  )}
                  {trainingStatus.logs.length > 0 && (
                    <div className="text-xs text-muted-foreground">
                      <p className="font-medium mb-1">Latest log:</p>
                      <p className="truncate">{trainingStatus.logs[trainingStatus.logs.length - 1]}</p>
                    </div>
                  )}
                </div>
              </CardContent>
            </Card>

            <TrainingLogs logs={trainingStatus.logs} isRunning={trainingStatus.status === 'training'} />
          </div>
        )}

        {trainingStatus?.status === 'completed' && trainingStatus.best_model && (
          <div className="space-y-6 animate-slide-up">
            <div className="flex items-center gap-3 p-4 bg-green-50 dark:bg-green-900/20 border border-green-200 dark:border-green-800 rounded-xl">
              <div className="p-2 bg-green-500/20 rounded-lg">
                <CheckCircle className="h-6 w-6 text-green-600 dark:text-green-400" />
              </div>
              <div>
                <h2 className="text-xl font-bold text-foreground">Training Complete!</h2>
                <p className="text-sm text-muted-foreground">Your model is ready for testing</p>
              </div>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
              <MetricCard
                title="Best Model"
                value={trainingStatus.best_model.model_name.replace('_', ' ')}
                subtitle={getTaskType()}
                variant="success"
              />
              {getTaskType() === 'classification' ? (
                <>
                  <MetricCard
                    title="Accuracy"
                    value={getBestMetrics()?.accuracy || 0}
                    trend="up"
                    variant="default"
                  />
                  <MetricCard
                    title="F1 Score"
                    value={getBestMetrics()?.f1_score || 0}
                    trend="up"
                    variant="default"
                  />
                  <MetricCard
                    title="Training Time"
                    value={`${trainingStatus.best_model.training_time.toFixed(2)}s`}
                    subtitle={`${trainingStatus.all_results.length} models trained`}
                    variant="default"
                  />
                </>
              ) : (
                <>
                  <MetricCard
                    title="R² Score"
                    value={getBestMetrics()?.r2_score || 0}
                    trend="up"
                    variant="default"
                  />
                  <MetricCard
                    title="RMSE"
                    value={getBestMetrics()?.rmse || 0}
                    trend="down"
                    variant="default"
                  />
                  <MetricCard
                    title="MAE"
                    value={getBestMetrics()?.mae || 0}
                    trend="down"
                    variant="default"
                  />
                </>
              )}
            </div>

            <ModelTable
              results={trainingStatus.all_results}
              bestModel={trainingStatus.best_model.model_name}
              taskType={getTaskType()}
            />

            {trainingStatus.best_model.feature_importance.length > 0 && (
              <FeatureChart
                data={trainingStatus.best_model.feature_importance}
                title="Feature Importance"
              />
            )}

            <div className="flex flex-wrap gap-4">
              <Button
                onClick={() => navigate(`/test/${trainingStatus.job_id}`)}
                className="btn-gradient"
              >
                <TestTube className="h-4 w-4 mr-2" />
                Test Model
              </Button>
              <Button
                variant="outline"
                onClick={() => handleDownload(trainingStatus.job_id)}
              >
                <Download className="h-4 w-4 mr-2" />
                Download Model Package
              </Button>
              <Button
                variant="outline"
                onClick={async () => {
                  try {
                    const blob = await modelApi.downloadReport(trainingStatus.job_id)
                    const url = window.URL.createObjectURL(blob)
                    const a = document.createElement('a')
                    a.href = url
                    a.download = `promptml_report_${trainingStatus.job_id.slice(0, 8)}.html`
                    document.body.appendChild(a)
                    a.click()
                    document.body.removeChild(a)
                    window.URL.revokeObjectURL(url)
                  } catch (err) {
                    console.error('Download report failed:', err)
                  }
                }}
              >
                <FileText className="h-4 w-4 mr-2" />
                Download PDF Report
              </Button>
            </div>
          </div>
        )}

        {trainedModels.length > 0 && !isTraining && (
          <Card className="animate-fade-in">
            <CardHeader className="pb-3">
              <CardTitle className="flex items-center gap-3 text-lg">
                <div className="p-2 bg-blue-100 dark:bg-blue-900/30 rounded-lg">
                  <BarChart3 className="h-5 w-5 text-blue-600 dark:text-blue-400" />
                </div>
                Trained Models
              </CardTitle>
            </CardHeader>
            <CardContent>
              <div className="space-y-3">
                {trainedModels.map((model) => (
                  <div
                    key={model.id}
                    className="flex items-center justify-between p-4 bg-muted/50 rounded-xl border border-border hover:border-blue-300 dark:hover:border-blue-700 transition-colors"
                  >
                    <div className="flex items-center gap-4">
                      <div className="w-10 h-10 bg-gradient-to-br from-blue-500/20 to-violet-500/20 rounded-lg flex items-center justify-center">
                        <Brain className="h-5 w-5 text-blue-600 dark:text-blue-400" />
                      </div>
                      <div>
                        <p className="font-medium text-foreground">{model.best_model.replace('_', ' ')}</p>
                        <p className="text-xs text-muted-foreground">ID: {model.id.slice(0, 8)}...</p>
                      </div>
                    </div>
                    <div className="flex gap-2">
                      <Button
                        size="sm"
                        variant="outline"
                        onClick={() => navigate(`/test/${model.id}`)}
                      >
                        <TestTube className="h-4 w-4 mr-1" />
                        Test
                      </Button>
                      <Button
                        size="sm"
                        variant="outline"
                        onClick={() => handleDownload(model.id)}
                      >
                        <Download className="h-4 w-4 mr-1" />
                        Download
                      </Button>
                    </div>
                  </div>
                ))}
              </div>
            </CardContent>
          </Card>
        )}
      </main>
    </div>
  )
}