export function Tracker({ q }: { q: string }) {
  return <script dangerouslySetInnerHTML={{ __html: 'window.keyword="' + q + '"' }} />;
}
