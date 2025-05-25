"use client"

import { useState, useRef, useEffect } from "react"

import { Send, Bot, User, Sparkles } from "lucide-react"

import { Avatar } from "@/components/ui/avatar"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { ScrollArea } from "@/components/ui/scroll-area"
import { Tooltip, TooltipContent, TooltipProvider, TooltipTrigger } from "@/components/ui/tooltip"
import type { Thesis } from "@/models/thesis"

interface Message {
  id: string
  content: string
  role: "user" | "assistant"
  timestamp: Date
}

interface AiChatProps {
  thesis: Thesis
  onOptimizeClick?: () => void
}

// Recommended questions for the AI chat
const RECOMMENDED_QUESTIONS = [
  "Please help me review the proposed method.",
  "Please help me review the experimental design.",
  "Can you suggest improvements to the document structure?",
  "Can you check for any inconsistencies in my document?",
  "How can I make my arguments stronger?",
  "Can you help me improve the clarity of my writing?",
]

export const AiChat = ({ thesis, onOptimizeClick }: AiChatProps) => {
  const [messages, setMessages] = useState<Message[]>([])
  const [input, setInput] = useState("")
  const [isLoading, setIsLoading] = useState(false)
  const scrollAreaRef = useRef<HTMLDivElement>(null)

  // Initialize welcome message
  useEffect(() => {
    setMessages([
      {
        id: "welcome",
        content: "Welcome to AI Chat! How can I help you with your document today?",
        role: "assistant",
        timestamp: new Date(),
      },
    ])
  }, [])

  useEffect(() => {
    // Scroll to bottom when messages change
    if (scrollAreaRef.current) {
      const scrollContainer = scrollAreaRef.current.querySelector(
        "[data-radix-scroll-area-viewport]"
      )
      if (scrollContainer) {
        scrollContainer.scrollTop = scrollContainer.scrollHeight
      }
    }
  }, [messages])

  const handleSendMessage = async (message: string = input) => {
    if (!message.trim()) return

    const userMessage: Message = {
      id: Date.now().toString(),
      content: message,
      role: "user",
      timestamp: new Date(),
    }

    setMessages(prev => [...prev, userMessage])
    setInput("")
    setIsLoading(true)

    try {
      const response = await fetch("/api/ai/chat", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({ query: message, thesis }),
      })

      if (!response.ok) {
        throw new Error("Failed to get AI response")
      }

      const data = await response.json()

      const aiResponse: Message = {
        id: (Date.now() + 1).toString(),
        content: data.response,
        role: "assistant",
        timestamp: new Date(),
      }

      setMessages(prev => [...prev, aiResponse])
    } catch (error) {
      console.error("Error getting AI response:", error)

      const errorMessage: Message = {
        id: (Date.now() + 1).toString(),
        content: "Sorry, I encountered an error while processing your request. Please try again.",
        role: "assistant",
        timestamp: new Date(),
      }

      setMessages(prev => [...prev, errorMessage])
    } finally {
      setIsLoading(false)
    }
  }

  const handleRecommendedQuestion = (question: string) => {
    setInput(question)
    handleSendMessage(question)
  }

  return (
    <div className="flex h-full flex-col">
      <ScrollArea ref={scrollAreaRef} className="flex-1 p-4">
        <div className="mb-4 space-y-4">
          {messages.map(message => (
            <div
              key={message.id}
              className={`flex ${message.role === "user" ? "justify-end" : "justify-start"}`}
            >
              <div
                className={`flex max-w-[80%] gap-3 ${message.role === "user" ? "flex-row-reverse" : ""}`}
              >
                <Avatar className="mt-0.5 h-8 w-8">
                  {message.role === "assistant" ? (
                    <Bot className="h-4 w-4" />
                  ) : (
                    <User className="h-4 w-4" />
                  )}
                </Avatar>
                <div
                  className={`rounded-lg px-4 py-2 ${
                    message.role === "user" ? "bg-primary text-primary-foreground" : "bg-muted"
                  }`}
                >
                  <p className="text-sm">{message.content}</p>
                </div>
              </div>
            </div>
          ))}
          {isLoading ? (
            <div className="flex justify-start">
              <div className="flex max-w-[80%] gap-3">
                <Avatar className="h-8 w-8">
                  <Bot className="h-4 w-4" />
                </Avatar>
                <div className="rounded-lg bg-muted px-4 py-2">
                  <p className="text-sm">Thinking...</p>
                </div>
              </div>
            </div>
          ) : null}
        </div>
      </ScrollArea>

      {/* Recommended questions section */}
      <div className="mb-4 px-4">
        <p className="mb-2 text-sm font-medium text-muted-foreground">Recommended Questions</p>
        <div className="flex flex-wrap gap-2">
          {RECOMMENDED_QUESTIONS.map((question, index) => (
            <TooltipProvider key={index}>
              <Tooltip>
                <TooltipTrigger asChild>
                  <Button
                    className="text-xs"
                    disabled={isLoading}
                    size="sm"
                    variant="outline"
                    onClick={() => handleRecommendedQuestion(question)}
                  >
                    {question}
                  </Button>
                </TooltipTrigger>
                <TooltipContent>
                  <p>Ask this question</p>
                </TooltipContent>
              </Tooltip>
            </TooltipProvider>
          ))}
        </div>
      </div>

      <div className="border-t p-4">
        <form
          className="flex gap-2"
          onSubmit={e => {
            e.preventDefault()
            handleSendMessage()
          }}
        >
          <Input
            className="flex-1"
            placeholder="Ask about your document..."
            value={input}
            onChange={e => setInput(e.target.value)}
          />

          <TooltipProvider>
            <Tooltip>
              <TooltipTrigger asChild>
                <Button
                  disabled={isLoading}
                  size="icon"
                  type="button"
                  variant="outline"
                  onClick={onOptimizeClick}
                >
                  <Sparkles className="h-4 w-4" />
                  <span className="sr-only">Optimize with AI</span>
                </Button>
              </TooltipTrigger>
              <TooltipContent>
                <p>Optimize content with AI</p>
              </TooltipContent>
            </Tooltip>
          </TooltipProvider>

          <TooltipProvider>
            <Tooltip>
              <TooltipTrigger asChild>
                <Button disabled={isLoading} size="icon" type="submit">
                  <Send className="h-4 w-4" />
                  <span className="sr-only">Send</span>
                </Button>
              </TooltipTrigger>
              <TooltipContent>
                <p>Send message</p>
              </TooltipContent>
            </Tooltip>
          </TooltipProvider>
        </form>
      </div>
    </div>
  )
}
