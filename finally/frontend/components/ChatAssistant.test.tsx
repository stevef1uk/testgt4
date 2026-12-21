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