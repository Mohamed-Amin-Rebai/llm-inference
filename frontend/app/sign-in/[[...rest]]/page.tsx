import { SignIn } from "@clerk/nextjs";
import { SiteHeader } from "../../../components/site-header";

export default function SignInPage() {
  return (
    <div className="auth-page">
      <SiteHeader />
      <div className="auth-content auth-content-centered">
        <SignIn
          routing="path"
          path="/sign-in"
          appearance={{
            variables: {
              colorPrimary: "#2a9d72",
              colorBackground: "#ffffff",
              colorInputBackground: "#f7f8f5",
              colorInputText: "#17211f",
              colorText: "#17211f",
              colorTextSecondary: "#5c6863",
              colorNeutral: "#17211f",
              colorDanger: "#dc2626",
              borderRadius: "0.65rem",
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
