"use client";

export default function LoadingSpinner({ message }: { message?: string }) {
  return (
    <div className="flex items-center justify-center gap-3 py-8">
      <div className="h-6 w-6 animate-spin rounded-full border-2 border-blue-500 border-t-transparent" />
      {message && <p className="text-gray-400">{message}</p>}
    </div>
  );
}
