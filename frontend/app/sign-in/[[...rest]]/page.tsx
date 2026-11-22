import { SignIn } from "@clerk/nextjs";
import { SiteHeader } from "../../../components/site-header";

export default function SignInPage() {
  return (
    <div className="auth-page">
      <SiteHeader />
      <div aria-hidden className="auth-glow">
        <div />
      </div>
      <div className="auth-grid" aria-hidden="true" />
      <div className="auth-content auth-content-centered">
        <SignIn
          routing="path"
          path="/sign-in"
          appearance={{
            variables: {
              colorPrimary: "#6366f1",
              colorBackground: "#202438",
              colorInputBackground: "#2b3045",
              colorInputText: "#f1f3fa",
              colorText: "#f1f3fa",
              colorTextSecondary: "#aeb5c9",
              colorDanger: "#f87171",
              borderRadius: "0.75rem",
              fontFamily: "inherit",
            },
            elements: {
              rootBox: "auth-root",
              card: "auth-card",
              main: "auth-main",
              formFieldInput: "auth-input",
              formButtonPrimary: "auth-button",
              headerTitle: "auth-title",
              headerSubtitle: "auth-subtitle",
              footerActionText: "auth-subtitle",
              footerActionLink: "auth-link",
            },
          }}
        />
      </div>
    </div>
  );
}
