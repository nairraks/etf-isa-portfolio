export interface A2UISurface {
  surfaceId: string;
  surfaceUpdate: {
    surfaceId: string;
    components: A2UIComponentNode[];
  };
  dataModelUpdate?: {
    surfaceId: string;
    contents: Record<string, unknown>;
  };
  beginRendering: {
    surfaceId: string;
    root: string;
  };
}

export interface A2UIComponentNode {
  id: string;
  component: Record<string, Record<string, unknown>>;
}

export interface SnapshotDraft {
  surface: A2UISurface;
  portfolioYear: number;
  analysisType: string;
  questionPrompt: string;
  suggestedTitle: string;
  suggestedTags: string[];
  metricsSummary: Record<string, unknown>;
}
