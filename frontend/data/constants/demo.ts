/** Sample accounts and data for showing the portals without a backend. Never set this on a site real people use. */
export const isDemoMode = () => !process.env.BACKEND_URL && process.env.FORGE_DEMO_MODE === "true";
