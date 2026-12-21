// @jest-environment jsdom
import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import "@testing-library/jest-dom";
import ChatAssistant from "./ChatAssistant";

describe("ChatAssistant", () => {
  afterEach(() => {
    jest.restoreAllMocks();
  });

  it("renders an input and a send button", () => {
    render(<ChatAssistant />);
    expect(screen.getByLabelText("Chat message")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Send" })).toBeDisabled();
  });

  it("posts the message to /api/chat and shows the assistant reply", async () => {
    const fetchMock = jest.fn().mockResolvedValue({
      ok: true,
      status: 200,
      json: async () => ({ reply: "Hello from FinAlly" }),
    });
    global.fetch = fetchMock as unknown as typeof fetch;

    render(<ChatAssistant />);
    const input = screen.getByLabelText("Chat message");
    fireEvent.change(input, { target: { value: "hi" } });
    fireEvent.click(screen.getByRole("button", { name: "Send" }));

    expect(await screen.findByText("Hello from FinAlly")).toBeInTheDocument();
    expect(screen.getByText("hi")).toBeInTheDocument();
    expect(fetchMock).toHaveBeenCalledWith(
      "/api/chat",
      expect.objectContaining({ method: "POST" }),
    );
    const body = JSON.parse(fetchMock.mock.calls[0][1].body);
    expect(body).toEqual({ message: "hi", history: [] });
  });

  it("renders a Trade Fill badge for executed trades", async () => {
    global.fetch = jest.fn().mockResolvedValue({
      ok: true,
      status: 200,
      json: async () => ({
        reply: "Bought AAPL.",
        executed: [
          {
            type: "trade",
            result: { ok: true, ticker: "AAPL", side: "buy", quantity: 2, price: 190.5, error: null },
          },
        ],
      }),
    }) as unknown as typeof fetch;

    render(<ChatAssistant />);
    fireEvent.change(screen.getByLabelText("Chat message"), { target: { value: "buy" } });
    fireEvent.click(screen.getByRole("button", { name: "Send" }));

    const badge = await screen.findByTestId("trade-fill");
    expect(badge).toHaveTextContent("✓ Trade Fill: BUY 2 AAPL @ $190.50");
  });

  it("does not render a badge for rejected trades", async () => {
    global.fetch = jest.fn().mockResolvedValue({
      ok: true,
      status: 200,
      json: async () => ({
        reply: "Could not buy.",
        executed: [{ type: "trade", result: { ok: false, error: "No price available" } }],
      }),
    }) as unknown as typeof fetch;

    render(<ChatAssistant />);
    fireEvent.change(screen.getByLabelText("Chat message"), { target: { value: "buy" } });
    fireEvent.click(screen.getByRole("button", { name: "Send" }));

    expect(await screen.findByText("Could not buy.")).toBeInTheDocument();
    expect(screen.queryByTestId("trade-fill")).toBeNull();
  });

  it("disables input and send while a request is pending", async () => {
    let resolveFetch: (value: unknown) => void = () => {};
    global.fetch = jest.fn().mockReturnValue(
      new Promise((resolve) => {
        resolveFetch = resolve;
      }),
    ) as unknown as typeof fetch;

    render(<ChatAssistant />);
    fireEvent.change(screen.getByLabelText("Chat message"), { target: { value: "hi" } });
    fireEvent.click(screen.getByRole("button", { name: "Send" }));

    expect(screen.getByLabelText("Chat message")).toBeDisabled();
    expect(screen.getByRole("button", { name: "Send" })).toBeDisabled();

    resolveFetch({ ok: true, status: 200, json: async () => ({ reply: "done" }) });
    expect(await screen.findByText("done")).toBeInTheDocument();
    expect(screen.getByLabelText("Chat message")).not.toBeDisabled();
  });

  it("renders markup in replies as plain text", async () => {
    global.fetch = jest.fn().mockResolvedValue({
      ok: true,
      status: 200,
      json: async () => ({ reply: "<img src=x onerror=alert(1)>safe" }),
    }) as unknown as typeof fetch;

    const { container } = render(<ChatAssistant />);
    fireEvent.change(screen.getByLabelText("Chat message"), { target: { value: "hi" } });
    fireEvent.click(screen.getByRole("button", { name: "Send" }));

    expect(await screen.findByText("<img src=x onerror=alert(1)>safe")).toBeInTheDocument();
    expect(container.querySelector("img")).toBeNull();
  });

  it("shows an alert when the request fails", async () => {
    global.fetch = jest
      .fn()
      .mockResolvedValue({ ok: false, status: 500, json: async () => ({}) }) as unknown as typeof fetch;

    render(<ChatAssistant />);
    fireEvent.change(screen.getByLabelText("Chat message"), { target: { value: "hi" } });
    fireEvent.click(screen.getByRole("button", { name: "Send" }));

    await waitFor(() => expect(screen.getByRole("alert")).toHaveTextContent("500"));
  });
});