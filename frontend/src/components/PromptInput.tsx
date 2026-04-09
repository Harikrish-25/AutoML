import React, { useState } from 'react'
import { Sparkles, Lightbulb } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Textarea } from '@/components/ui/textarea'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'

interface PromptInputProps {
  onSubmit: (prompt: string) => void
  disabled?: boolean
}

const examplePrompts = [
  "Build a model to predict house prices based on size, bedrooms, location, and age",
  "Create a classifier to predict if a customer will buy a product or not",
  "Predict sales volume based on advertising spend, season, and competitor pricing",
  "Classify iris flowers into species based on petal and sepal measurements",
  "Predict employee performance based on experience, education, and skills",
]

export default function PromptInput({ onSubmit, disabled }: PromptInputProps) {
  const [prompt, setPrompt] = useState('')
  const [showExamples, setShowExamples] = useState(false)

  const handleSubmit = () => {
    if (prompt.trim()) {
      onSubmit(prompt.trim())
    }
  }

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      handleSubmit()
    }
  }

  return (
    <Card className="w-full">
      <CardHeader className="pb-3">
        <CardTitle className="flex items-center gap-2 text-lg">
          <div className="p-2 bg-blue-100 dark:bg-blue-900/30 rounded-lg">
            <Sparkles className="h-5 w-5 text-blue-600 dark:text-blue-400" />
          </div>
          What do you want to predict?
        </CardTitle>
      </CardHeader>
      <CardContent className="space-y-4">
        <Textarea
          value={prompt}
          onChange={(e) => setPrompt(e.target.value)}
          onKeyDown={handleKeyDown}
          placeholder="Describe what you want to predict. Example: Predict house prices based on square footage, number of bedrooms, location, and year built..."
          className="min-h-[120px] resize-none"
          disabled={disabled}
        />

        <div className="flex items-center justify-between flex-wrap gap-3">
          <button
            onClick={() => setShowExamples(!showExamples)}
            className="flex items-center gap-2 text-sm text-muted-foreground hover:text-foreground transition-colors"
          >
            <Lightbulb className="h-4 w-4" />
            {showExamples ? 'Hide examples' : 'Need ideas?'}
          </button>

          <Button
            onClick={handleSubmit}
            disabled={disabled || !prompt.trim()}
            className="btn-gradient"
          >
            <Sparkles className="h-4 w-4 mr-2" />
            Train Model
          </Button>
        </div>

        {showExamples && (
          <div className="p-4 bg-muted/50 rounded-xl space-y-2 animate-fade-in">
            <p className="text-sm font-medium text-foreground mb-3">Describe your task like this:</p>
            {examplePrompts.map((example, index) => (
              <button
                key={index}
                onClick={() => {
                  setPrompt(example)
                  setShowExamples(false)
                }}
                className="block w-full text-left text-sm text-muted-foreground hover:text-foreground p-2 rounded-lg hover:bg-background transition-colors"
              >
                "{example}"
              </button>
            ))}
          </div>
        )}
      </CardContent>
    </Card>
  )
}