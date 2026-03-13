"use client";

interface TextPanelProps {
  title: string;
  content: string;
}

export default function TextPanel({ title, content }: TextPanelProps) {
  return (
    <div className="rounded-lg bg-gray-800 p-4">
      <h3 className="mb-2 text-sm font-semibold text-gray-300">{title}</h3>
      <p className="whitespace-pre-wrap text-sm leading-relaxed text-gray-400">
        {content}
      </p>
    </div>
  );
}
