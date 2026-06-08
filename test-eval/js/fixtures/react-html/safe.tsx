import DOMPurify from "isomorphic-dompurify";
export function Result({ html }: { html: string }) {
  return <div dangerouslySetInnerHTML={{ __html: DOMPurify.sanitize(html) }} />;
}
