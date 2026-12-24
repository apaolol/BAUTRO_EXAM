const friendButton = document.getElementById("friendButton");
const friendStatus = document.getElementById("friendStatus");
const memberId = new URLSearchParams(location.search).get("id");
let member;

function showFriendship() {
    const state = member.relationship?.state;
    const labels = {
        outgoing_pending: ["Cancel Request", "✓ Friend request sent"],
        incoming_pending: ["Accept Request", "Friend request received"],
        friends: ["Remove Friend", "✓ Friends"],
    };
    const [label, status] = labels[state] || ["Add Friend", ""];
    friendButton.textContent = label;
    friendStatus.textContent = status;
}

async function addFriend() {
    if (!member || friendButton.disabled) return;
    const relationship = member.relationship;
    if (relationship?.state === "friends" && !confirm("Remove this friend?")) return;
    friendButton.disabled = true;
    try {
        if (!relationship) {
            const sent = await api("/friendships", { method: "POST", data: { recipient_id: member.id } });
            member.relationship = { id: sent.id, state: "outgoing_pending" };
        } else if (relationship.state === "incoming_pending") {
            await api("/friendships/" + relationship.id, { method: "PATCH", data: { status: "accepted" } });
            member.relationship = { id: relationship.id, state: "friends" };
        } else {
            await api("/friendships/" + relationship.id, { method: "DELETE" });
            member.relationship = null;
        }
        showFriendship();
    } catch (error) {
        if (error.status === 409 || error.status === 404) {
            try {
                member = await api("/users/" + member.id);
                showFriendship();
            } catch (refreshError) {
                reportError(refreshError);
            }
        }
        if (error.message) friendStatus.textContent = error.message;
    } finally {
        friendButton.disabled = false;
    }
}

async function loadMember() {
    if (!memberId || !/^[1-9][0-9]*$/.test(memberId)) {
        friendStatus.textContent = "Open a member’s profile from the feed.";
        return;
    }
    const [profile, own] = await Promise.all([api("/users/" + memberId), api("/users/me")]);
    if (profile.id === own.id) {
        location.replace("profile.html");
        return;
    }
    member = profile;
    showProfile(member);
    showFriendship();
    friendButton.disabled = false;
}

friendButton.disabled = true;
if (requireSession()) {
    loadMember().catch((error) => { friendStatus.textContent = error.message; });
}
