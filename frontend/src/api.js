import axios from "axios";

export const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL || "/api",
  timeout: 60000,
});
api.interceptors.request.use((config) => {
  const session = JSON.parse(sessionStorage.getItem("session"));
  if (session) config.headers.Authorization = "Bearer " + session.access_token;
  return config;
});
api.interceptors.response.use(
  (response) => response.data,
  (error) => {
    if (error.response?.status === 401 && sessionStorage.getItem("session")) {
      sessionStorage.removeItem("session");
      window.location.reload();
    }
    return Promise.reject(
      new Error(
        error.response?.data?.detail ||
          "Could not reach the service. Please try again.",
      ),
    );
  },
);
export const money = (value) =>
  Number(value).toLocaleString("en-IN", {
    style: "currency",
    currency: "INR",
    maximumFractionDigits: 2,
    minimumFractionDigits: 0,
  });
export const time = (value) =>
  new Date(value).toLocaleString("en-IN", {
    dateStyle: "medium",
    timeStyle: "short",
  });
export const label = (value) => value?.replaceAll("_", " ").toLowerCase();
