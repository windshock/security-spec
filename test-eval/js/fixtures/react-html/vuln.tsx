export function Result({ html }: { html: string }) {
  return <div dangerouslySetInnerHTML={{ __html: html }} />;
}
