export default function ThesisAnalysisLayout({ children }: { children: React.ReactNode }) {
  // Parent thesis layout uses overflow-hidden for the editor workspace; analysis
  // needs page scroll for the long review report.
  return <div className="h-full min-h-0 overflow-y-auto bg-background">{children}</div>
}
