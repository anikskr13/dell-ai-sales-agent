import { expect, test, vi, afterEach } from "vitest";
import { render, fireEvent, screen, cleanup } from "@testing-library/react";
import App from "../src/App";
import { api } from "../src/api";
import AdminDashboard from "../src/pages/AdminDashboard";

afterEach(() => {
  cleanup();
  sessionStorage.clear();
  vi.restoreAllMocks();
});
Element.prototype.scrollIntoView = () => {};
global.ResizeObserver = class {
  observe() {}
  disconnect() {}
  unobserve() {}
};
test("registration and explicit two-step order confirmation", async () => {
  const product = {
    id: 1,
    name: "Inspiron 15",
    price_inr: "54990.00",
    specs: { ram_gb: 16 },
  };
  const card = {
    products: [product],
    reply: "For coding",
    lead_stage: "RECOMMENDED",
  };
  vi.spyOn(api, "get").mockResolvedValue({ name: "Maya", leads: [] });
  const post = vi
    .spyOn(api, "post")
    .mockResolvedValueOnce({ access_token: "synthetic", role: "customer" })
    .mockResolvedValueOnce({ id: 1, conversation_id: 7 })
    .mockResolvedValueOnce(card)
    .mockResolvedValueOnce({
      reply: "Simulated order confirmed",
      lead_stage: "CONVERTED",
    });
  render(<App />);
  fireEvent.submit(screen.getByText("Create account").closest("form"));
  fireEvent.click(await screen.findByText(/I need a coding laptop/));
  fireEvent.click(await screen.findByText("Review order"));
  expect(post).toHaveBeenCalledTimes(3);
  fireEvent.click(screen.getByText(/Confirm ₹/));
  expect(await screen.findByText("Simulated order confirmed")).toBeTruthy();
  expect(post).toHaveBeenLastCalledWith(
    "/chat",
    expect.objectContaining({
      confirmation: "order",
      product_id: 1,
      price_inr: "54990.00",
    }),
  );
});
test("manager navigates dashboard sections and empty states", async () => {
  vi.spyOn(api, "get").mockImplementation(async (url) => {
    if (url === "/health") return { demo: true };
    if (url.endsWith("metrics"))
      return {
        total: 0,
        funnel: {},
        demand: {},
        objections: {},
        lost_reasons: {},
        intents: {},
        recommendations: [],
      };
    return [];
  });
  render(<AdminDashboard />);
  await screen.findByText("Total leads");
  for (const name of [
    "Leads",
    "Follow-ups",
    "Escalations",
    "Reports",
    "AI evaluation",
  ]) {
    fireEvent.click(screen.getByRole("button", { name }));
    expect(await screen.findByText("No results for this view.")).toBeTruthy();
  }
});
