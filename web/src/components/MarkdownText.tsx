import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";

interface Props {
  content: string;
}

export function MarkdownText({ content }: Props) {
  return (
    <div className="space-y-2 text-sm leading-relaxed text-slate-800">
      <ReactMarkdown
        remarkPlugins={[remarkGfm]}
        components={{
          h1: ({ children }) => <h1 className="mt-3 text-base font-bold text-slate-900">{children}</h1>,
          h2: ({ children }) => <h2 className="mt-2.5 text-sm font-bold text-slate-900">{children}</h2>,
          h3: ({ children }) => <h3 className="mt-2 text-sm font-semibold text-indigo-700">{children}</h3>,
          p: ({ children }) => <p className="leading-relaxed">{children}</p>,
          ul: ({ children }) => <ul className="list-disc space-y-1 pl-5">{children}</ul>,
          ol: ({ children }) => <ol className="list-decimal space-y-1 pl-5">{children}</ol>,
          li: ({ children }) => <li className="text-slate-700">{children}</li>,
          strong: ({ children }) => <strong className="font-semibold text-slate-900">{children}</strong>,
          code: ({ children }) => (
            <code className="rounded bg-slate-200/70 px-1.5 py-0.5 font-mono text-xs text-indigo-700">
              {children}
            </code>
          ),
          hr: () => <hr className="my-2 border-slate-200" />,
          table: ({ children }) => (
            <div className="my-2 overflow-auto rounded-lg border border-slate-200">
              <table className="w-full text-left text-xs">{children}</table>
            </div>
          ),
          th: ({ children }) => <th className="bg-slate-100 px-2.5 py-1.5 font-semibold text-slate-700">{children}</th>,
          td: ({ children }) => <td className="border-t border-slate-100 px-2.5 py-1.5 text-slate-700">{children}</td>,
        }}
      >
        {content}
      </ReactMarkdown>
    </div>
  );
}
