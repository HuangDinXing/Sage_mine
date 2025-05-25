"use client"

import React from "react"

import { FileText, FileType, MessageSquare } from "lucide-react"

import { Tabs, TabsList, TabsTrigger } from "@/components/ui/tabs"
import type { PreviewTab } from "@/config/app-config"

interface PreviewTabsProps {
  activeTab: PreviewTab
  onTabChange: (tab: PreviewTab) => void
}

export const PreviewTabs = React.memo<PreviewTabsProps>(({ activeTab, onTabChange }) => (
  <Tabs
    className="w-auto"
    value={activeTab}
    onValueChange={value => {
      if (value === "markdown" || value === "docx" || value === "chat") {
        onTabChange(value as PreviewTab)
      }
    }}
  >
    <TabsList>
      <TabsTrigger value="markdown">
        <FileText className="mr-2 h-4 w-4" />
        Markdown
      </TabsTrigger>
      <TabsTrigger value="docx">
        <FileType className="mr-2 h-4 w-4" />
        DOCX
      </TabsTrigger>
      <TabsTrigger value="chat">
        <MessageSquare className="mr-2 h-4 w-4" />
        AI Chat
      </TabsTrigger>
    </TabsList>
  </Tabs>
))

PreviewTabs.displayName = "PreviewTabs"
