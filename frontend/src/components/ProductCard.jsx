import { ArrowUpRight, Laptop } from "lucide-react";
import { money } from "../api";
export default function ProductCard({ product, onOrder }) {
  const { name, specs, source_url, price_inr, verified_at } = product;
  return (
    <article className="product">
      <div className="flex items-center justify-between">
        <Laptop size={24} className="text-blue-600" />
        <span className="overline">{product.category}</span>
      </div>
      <h3>{name}</h3>
      <b>{money(price_inr)} · demo</b>
      <p>
        {specs.cpu} · {specs.screen_inches}″ {specs.display}
      </p>
      <p>
        {specs.ram_gb} GB {specs.memory} · {specs.ssd_gb} GB SSD {specs.gpu}
      </p>
      <a
        href={source_url}
        target="_blank"
        rel="noreferrer"
        title={"Checked " + verified_at}
      >
        Dell specifications <ArrowUpRight size={14} />
      </a>
      {onOrder && (
        <button className="secondary mt-auto" onClick={() => onOrder(product)}>
          Review order
        </button>
      )}
    </article>
  );
}
