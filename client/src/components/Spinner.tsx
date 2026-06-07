interface SpinnerProps {
  size?: 'sm' | 'md' | 'lg';
  label?: string;
}

const sizeClasses = {
  sm: 'h-5 w-5 border-2',
  md: 'h-8 w-8 border-[3px]',
  lg: 'h-12 w-12 border-4',
};

export function Spinner({ size = 'md', label }: SpinnerProps) {
  return (
    <div className="flex flex-col items-center justify-center gap-3" role="status">
      <div
        className={`${sizeClasses[size]} animate-spin rounded-full border-slate-200 border-t-accent`}
        aria-hidden
      />
      {label && (
        <p className="text-sm text-slate-600 animate-pulse">{label}</p>
      )}
      <span className="sr-only">{label ?? 'Загрузка'}</span>
    </div>
  );
}
