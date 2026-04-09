import { useState, useEffect } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import { ArrowLeft, Play, AlertCircle, RefreshCw, Brain } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { modelApi, ModelSchema, PredictionResponse } from '@/services/api'
import ThemeToggle from '@/components/ThemeToggle'

export default function Test() {
  const { modelId } = useParams<{ modelId: string }>()
  const navigate = useNavigate()
  
  const [schema, setSchema] = useState<ModelSchema | null>(null)
  const [loading, setLoading] = useState(true)
  const [predicting, setPredicting] = useState(false)
  const [prediction, setPrediction] = useState<PredictionResponse | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [formData, setFormData] = useState<Record<string, string>>({})
  const [history, setHistory] = useState<{ input: Record<string, string>; output: PredictionResponse }[]>([])

  useEffect(() => {
    if (modelId) {
      loadSchema()
    }
  }, [modelId])

  const loadSchema = async () => {
    try {
      const schemaData = await modelApi.getSchema(modelId!)
      setSchema(schemaData)
      const initialFormData: Record<string, string> = {}
      schemaData.features.forEach((feature) => {
        initialFormData[feature] = ''
      })
      setFormData(initialFormData)
    } catch (err) {
      setError('Failed to load model schema')
    } finally {
      setLoading(false)
    }
  }

  const handleInputChange = (feature: string, value: string) => {
    setFormData((prev) => ({ ...prev, [feature]: value }))
  }

  const handlePredict = async () => {
    if (!modelId) return

    setPredicting(true)
    setError(null)

    try {
      const numericData: Record<string, number> = {}
      Object.entries(formData).forEach(([key, value]) => {
        numericData[key] = parseFloat(value) || 0
      })

      const result = await modelApi.predict(modelId, numericData)
      setPrediction(result)
      setHistory((prev) => [{ input: { ...formData }, output: result }, ...prev.slice(0, 9)])
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Prediction failed')
    } finally {
      setPredicting(false)
    }
  }

  const handleReset = () => {
    if (schema) {
      const initialFormData: Record<string, string> = {}
      schema.features.forEach((feature) => {
        initialFormData[feature] = ''
      })
      setFormData(initialFormData)
      setPrediction(null)
    }
  }

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <div className="text-center">
          <div className="w-16 h-16 mx-auto mb-4 rounded-2xl bg-gradient-to-br from-blue-500 to-violet-500 flex items-center justify-center shadow-lg shadow-blue-500/20">
            <RefreshCw className="h-8 w-8 animate-spin text-white" />
          </div>
          <p className="text-muted-foreground">Loading model...</p>
        </div>
      </div>
    )
  }

  if (!schema) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <Card className="max-w-md">
          <CardContent className="text-center py-8">
            <div className="w-16 h-16 mx-auto mb-4 rounded-2xl bg-red-100 dark:bg-red-900/30 flex items-center justify-center">
              <AlertCircle className="h-8 w-8 text-red-600 dark:text-red-400" />
            </div>
            <p className="text-foreground mb-4">Model not found</p>
            <Button onClick={() => navigate('/')} className="btn-gradient">
              Back to Dashboard
            </Button>
          </CardContent>
        </Card>
      </div>
    )
  }

  return (
    <div className="min-h-screen">
      <header className="sticky top-0 z-50 bg-background/80 backdrop-blur-xl border-b">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-4 flex items-center justify-between">
          <div className="flex items-center gap-4">
            <Button 
              variant="ghost" 
              size="sm" 
              onClick={() => navigate('/')}
              className="hover:bg-muted"
            >
              <ArrowLeft className="h-4 w-4 mr-2" />
              Back
            </Button>
            <div className="flex items-center gap-3">
              <div className="w-10 h-10 bg-gradient-to-br from-blue-500 to-violet-500 rounded-xl flex items-center justify-center shadow-lg">
                <Brain className="h-5 w-5 text-white" />
              </div>
              <div>
                <h1 className="text-xl font-bold text-foreground">Test Model</h1>
                <p className="text-xs text-muted-foreground">Make predictions</p>
              </div>
            </div>
          </div>
          <div className="flex items-center gap-3">
            <span className="px-3 py-1.5 bg-blue-100 dark:bg-blue-900/30 text-blue-700 dark:text-blue-300 rounded-lg text-sm font-medium">
              {schema.task_type}
            </span>
            <ThemeToggle />
          </div>
        </div>
      </header>

      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <Card className="animate-fade-in">
            <CardHeader className="pb-4">
              <CardTitle className="flex items-center gap-3 text-lg text-foreground">
                <div className="p-2 bg-blue-100 dark:bg-blue-900/30 rounded-lg">
                  <Play className="h-5 w-5 text-blue-600 dark:text-blue-400" />
                </div>
                Input Features
              </CardTitle>
              <p className="text-sm text-muted-foreground mt-1">
                Target: <span className="font-medium text-foreground">{schema.target_column}</span>
              </p>
            </CardHeader>
            <CardContent className="space-y-4">
              {schema.features.map((feature) => (
                <div key={feature} className="space-y-2">
                  <label className="text-sm font-medium text-foreground">
                    {feature}
                  </label>
                  <Input
                    type="text"
                    value={formData[feature] || ''}
                    onChange={(e) => handleInputChange(feature, e.target.value)}
                    placeholder={`Enter ${feature}`}
                    className="h-10"
                  />
                </div>
              ))}

              {error && (
                <div className="p-3 bg-red-50 dark:bg-red-900/20 border border-red-200 dark:border-red-800 rounded-lg flex items-center gap-2 text-red-600 dark:text-red-400">
                  <AlertCircle className="h-4 w-4 flex-shrink-0" />
                  <span className="text-sm">{error}</span>
                </div>
              )}

              <div className="flex gap-3 pt-4">
                <Button
                  onClick={handlePredict}
                  disabled={predicting || Object.values(formData).some((v) => !v)}
                  className="flex-1 btn-gradient"
                >
                  {predicting ? (
                    <>
                      <RefreshCw className="h-4 w-4 mr-2 animate-spin" />
                      Predicting...
                    </>
                  ) : (
                    <>
                      <Play className="h-4 w-4 mr-2" />
                      Predict
                    </>
                  )}
                </Button>
                <Button 
                  variant="outline" 
                  onClick={handleReset}
                >
                  Reset
                </Button>
              </div>
            </CardContent>
          </Card>

          <Card className="animate-fade-in">
            <CardHeader className="pb-4">
              <CardTitle className="flex items-center gap-3 text-lg text-foreground">
                <div className="p-2 bg-violet-100 dark:bg-violet-900/30 rounded-lg">
                  <Brain className="h-5 w-5 text-violet-600 dark:text-violet-400" />
                </div>
                Prediction Result
              </CardTitle>
            </CardHeader>
            <CardContent>
              {prediction ? (
                <div className="space-y-6">
                  <div className="p-8 bg-gradient-to-br from-blue-50 to-violet-50 dark:from-blue-900/20 dark:to-violet-900/20 border border-blue-200 dark:border-blue-800 rounded-2xl text-center">
                    <p className="text-sm text-muted-foreground mb-2">Prediction</p>
                    <p className="text-5xl font-bold gradient-text">
                      {String(prediction.prediction)}
                    </p>
                    {prediction.probability !== null && prediction.probability !== undefined && (
                      <div className="mt-4 inline-flex items-center gap-2 px-4 py-2 bg-green-100 dark:bg-green-900/30 rounded-full">
                        <div className="w-2 h-2 bg-green-500 rounded-full animate-pulse" />
                        <p className="text-sm text-green-700 dark:text-green-400">
                          Confidence: <span className="font-semibold">{(prediction.probability * 100).toFixed(1)}%</span>
                        </p>
                      </div>
                    )}
                  </div>
                  <div className="grid grid-cols-2 gap-4 p-4 bg-muted/50 rounded-xl">
                    <div>
                      <p className="text-xs text-muted-foreground">Model</p>
                      <p className="text-sm font-medium text-foreground">{prediction.model_name}</p>
                    </div>
                    <div>
                      <p className="text-xs text-muted-foreground">Task Type</p>
                      <p className="text-sm font-medium text-foreground">{prediction.task_type}</p>
                    </div>
                  </div>
                </div>
              ) : (
                <div className="text-center py-16 text-muted-foreground">
                  <div className="w-16 h-16 mx-auto mb-4 rounded-2xl bg-muted flex items-center justify-center">
                    <Play className="h-8 w-8 opacity-50" />
                  </div>
                  <p>Enter values and click Predict to see results</p>
                </div>
              )}
            </CardContent>
          </Card>
        </div>

        {history.length > 0 && (
          <Card className="mt-6 animate-slide-up">
            <CardHeader className="pb-4">
              <CardTitle className="text-lg text-foreground">Prediction History</CardTitle>
            </CardHeader>
            <CardContent>
              <div className="space-y-3">
                {history.map((item, index) => (
                  <div
                    key={index}
                    className="p-4 bg-muted/50 rounded-xl border border-border"
                  >
                    <div className="flex items-center justify-between mb-3">
                      <span className="px-3 py-1 bg-blue-100 dark:bg-blue-900/30 text-blue-700 dark:text-blue-300 rounded-lg text-sm font-medium">
                        Prediction: {String(item.output.prediction)}
                      </span>
                      {item.output.probability !== null && item.output.probability !== undefined && (
                        <span className="text-sm text-muted-foreground">
                          {(item.output.probability * 100).toFixed(1)}% confidence
                        </span>
                      )}
                    </div>
                    <div className="grid grid-cols-2 md:grid-cols-4 gap-2">
                      {Object.entries(item.input).slice(0, 8).map(([key, value]) => (
                        <div key={key} className="p-2 bg-background rounded-lg">
                          <span className="text-xs text-muted-foreground block">{key}</span>
                          <span className="text-sm font-medium">{value || '-'}</span>
                        </div>
                      ))}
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