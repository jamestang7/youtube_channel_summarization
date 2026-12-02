import Image from "next/image";

import { auth, signIn, signOut } from "@/auth";

export default async function AuthButton() {
  const session = await auth();
  const user = session?.user;

  if (!user) {
    return (
      <form
        action={async () => {
          "use server";
          await signIn("google");
        }}
      >
        <button className="auth-button" type="submit">
          Sign in with Google
        </button>
      </form>
    );
  }

  return (
    <div className="auth-shell">
      {user.image ? (
        <Image
          className="auth-avatar"
          src={user.image}
          alt={user.name ?? user.email ?? "Google profile"}
          width={32}
          height={32}
        />
      ) : (
        <div className="auth-avatar auth-avatar-fallback" aria-hidden="true">
          {(user.name ?? user.email ?? "U").slice(0, 1).toUpperCase()}
        </div>
      )}
      <div className="auth-meta">
        <span className="auth-name">{user.name ?? "Google user"}</span>
        <span className="auth-email">{user.email ?? "Signed in"}</span>
      </div>
      <form
        action={async () => {
          "use server";
          await signOut({ redirectTo: "/" });
        }}
      >
        <button className="auth-link" type="submit">
          Sign out
        </button>
      </form>
    </div>
  );
}
