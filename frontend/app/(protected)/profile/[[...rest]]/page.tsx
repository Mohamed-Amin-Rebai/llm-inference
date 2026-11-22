import { UserProfile } from "@clerk/nextjs";
import { SiteHeader } from "../../../../components/site-header";

export default function ProfilePage() {
  return (
    <main className="profile-page">
      <SiteHeader />
      <div className="profile-content">
        <UserProfile routing="path" path="/profile" />
      </div>
    </main>
  );
}
