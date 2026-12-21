import axios from "axios";
export function errorText(error: unknown) {
  if (axios.isAxiosError(error)) {
    const details = error.response?.data;
    if (details?.error?.message) return String(details.error.message);
    if (typeof details?.detail === "string") return details.detail;
    if (!error.response) return "Backend unreachable. Check that FastAPI is running and the API URL is correct.";
    return "Request failed (" + error.response.status + "). Please try again.";
  }
  return error instanceof Error ? error.message : "Something went wrong.";
}
