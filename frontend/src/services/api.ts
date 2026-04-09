import axios from 'axios'

const api = axios.create({
  baseURL: '/api',
  headers: {
    'Content-Type': 'application/json',
  },
})

api.interceptors.request.use((config) => {
  const token = localStorage.getItem('token')
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      localStorage.removeItem('token')
      window.location.href = '/login'
    }
    return Promise.reject(error)
  }
)

export interface AuthResponse {
  access_token: string
  token_type: string
  user: string
}

export interface ColumnInfo {
  name: string
  dtype: string
  unique_values?: number
  missing_values: number
  sample_values: unknown[]
}

export interface DatasetPreview {
  columns: ColumnInfo[]
  rows: Record<string, unknown>[]
  total_rows: number
  total_columns: number
}

export interface DatasetInfo {
  id: string
  filename: string
  preview: DatasetPreview
  uploaded_at: string
}

export interface TrainingStatus {
  job_id: string
  status: 'pending' | 'training' | 'completed' | 'failed'
  progress: number
  current_model?: string
  logs: string[]
  best_model?: ModelResult
  all_results: ModelResult[]
  llm_used: boolean
  config_used?: LLMConfig
  started_at?: string
  completed_at?: string
}

export interface LLMConfig {
  task_type: 'classification' | 'regression'
  target_column: string
  features: string[]
  preprocessing: Record<string, unknown>
  models: string[]
}

export interface ModelMetrics {
  accuracy?: number
  f1_score?: number
  precision?: number
  recall?: number
  rmse?: number
  mae?: number
  r2_score?: number
}

export interface FeatureImportance {
  feature: string
  importance: number
}

export interface ModelResult {
  model_name: string
  metrics: ModelMetrics
  feature_importance: FeatureImportance[]
  training_time: number
}

export interface PredictionResponse {
  model_id: string
  prediction: unknown
  probability?: number
  model_name: string
  task_type: 'classification' | 'regression'
}

export interface ModelSchema {
  features: string[]
  target_column: string
  task_type: string
  preprocessing: Record<string, unknown>
}

export const authApi = {
  login: async (username: string, password: string): Promise<AuthResponse> => {
    const response = await api.post('/auth/login', { username, password }, {
      headers: { 'Content-Type': 'application/json' }
    })
    return response.data
  },
  register: async (username: string, password: string): Promise<AuthResponse> => {
    const response = await api.post('/auth/register', { username, password }, {
      headers: { 'Content-Type': 'application/json' }
    })
    return response.data
  },
}

export const datasetApi = {
  upload: async (file: File): Promise<DatasetInfo> => {
    const formData = new FormData()
    formData.append('file', file)
    const response = await api.post('/upload', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    })
    return response.data
  },

  list: async (): Promise<DatasetInfo[]> => {
    const response = await api.get('/datasets')
    return response.data
  },

  get: async (id: string): Promise<DatasetInfo> => {
    const response = await api.get(`/datasets/${id}`)
    return response.data
  },

  delete: async (id: string): Promise<void> => {
    await api.delete(`/datasets/${id}`)
  },
}

export const trainingApi = {
  start: async (datasetId: string, prompt: string): Promise<{ job_id: string }> => {
    const response = await api.post('/train', { dataset_id: datasetId, prompt })
    return response.data
  },

  getStatus: async (jobId: string): Promise<TrainingStatus> => {
    const response = await api.get(`/jobs/${jobId}/status`)
    return response.data
  },

  listJobs: async (): Promise<TrainingStatus[]> => {
    const response = await api.get('/jobs')
    return response.data
  },
}

export const modelApi = {
  list: async (): Promise<{ id: string; task_type: string; target_column: string; best_model: string; metrics: ModelMetrics }[]> => {
    const response = await api.get('/models')
    return response.data
  },

  getDetails: async (id: string): Promise<{ config: any; metrics: ModelMetrics; feature_importance: Record<string, number> }> => {
    const response = await api.get(`/models/${id}`)
    return response.data
  },

  getSchema: async (id: string): Promise<ModelSchema> => {
    const response = await api.get(`/models/${id}/schema`)
    return response.data
  },

  predict: async (modelId: string, features: Record<string, unknown>): Promise<PredictionResponse> => {
    const response = await api.post(`/predict/${modelId}`, { features })
    return response.data
  },

  download: async (modelId: string): Promise<Blob> => {
    const response = await api.get(`/download/${modelId}`, { responseType: 'blob' })
    return response.data
  },

  downloadReport: async (modelId: string): Promise<Blob> => {
    const response = await api.get(`/download/${modelId}/report`, { responseType: 'blob' })
    return response.data
  },
}

export const datasetApiWithRows = {
  upload: async (file: File): Promise<DatasetInfo> => {
    const formData = new FormData()
    formData.append('file', file)
    const response = await api.post('/upload', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    })
    return response.data
  },
  removeRows: async (datasetId: string, rowsToRemove: number, fromBeginning: boolean = false): Promise<Blob> => {
    const response = await api.post(`/datasets/${datasetId}/remove-rows?rows_to_remove=${rowsToRemove}&from_beginning=${fromBeginning}`, {}, {
      responseType: 'blob'
    })
    return response.data
  },
}

export default api
