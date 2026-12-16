import { Sparkles } from "lucide-react";
import ProductCard from "./ProductCard";
export default function ChatMessage({ message, onOrder }) {
  const { role, content, response } = message;
  if (role === "customer") return <div className="mine">{content}</div>;
  return (
    <div className="reply">
      <div className="icon">
        <Sparkles size={19} />
      </div>
      <div className="min-w-0 flex-1">
        <strong>Atlas</strong>
        <div className="whitespace-pre-line mt-1">{content}</div>
        {response?.sources?.map((s) => (
          <a key={s.key} target="_blank" rel="noreferrer" href={s.url}>
            Comparison source ↗
          </a>
        ))}
        {response?.products?.length > 0 && (
          <div className="cards mt-4">
            {response.products.map((p) => (
              <ProductCard key={p.id} product={p} onOrder={onOrder} />
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
