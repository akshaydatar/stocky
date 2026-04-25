import { login, signup } from "./actions";

export default function LoginPage({ searchParams }: { searchParams: { error?: string } }) {
  const errorMsg = searchParams?.error;

  return (
    <div className="flex h-screen items-center justify-center bg-background">
      <div className="w-full max-w-sm rounded-2xl bg-card border border-border p-8 shadow-2xl">
        <h2 className="text-3xl font-bold mb-6 text-foreground tracking-tight">Login</h2>
        
        {errorMsg && (
          <div className="bg-[#FF5000]/10 border border-[#FF5000] text-[#FF5000] font-semibold p-3 rounded-lg mb-6 text-sm">
            {errorMsg}
          </div>
        )}
        
        
        <form className="space-y-4 text-sm">
          <div>
            <label className="block text-muted mb-1" htmlFor="email">Email</label>
            <input
              id="email"
              name="email"
              type="email"
              required
              className="w-full bg-background border border-border rounded-lg p-2.5 text-foreground focus:outline-none focus:ring-1 focus:ring-rhgreen transition-all"
            />
          </div>
          <div>
            <label className="block text-muted mb-1" htmlFor="password">Password</label>
            <input
              id="password"
              name="password"
              type="password"
              required
              className="w-full bg-background border border-border rounded-lg p-2.5 text-foreground focus:outline-none focus:ring-1 focus:ring-rhgreen transition-all"
            />
          </div>
          <div className="pt-2 flex flex-col gap-3">
            <button
              formAction={login}
              className="w-full bg-rhgreen hover:bg-rhgreen-hover text-black font-semibold rounded-lg p-2.5 transition-colors"
            >
              Log in
            </button>
            <button
              formAction={signup}
              className="w-full border border-border text-foreground hover:bg-border rounded-lg p-2.5 transition-colors"
            >
              Sign up
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
