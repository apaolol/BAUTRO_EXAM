let savedProfile;
let profileDraft;
const [editButton, saveButton] = document.querySelectorAll("#profileActions button");
editButton.disabled = true;
saveButton.disabled = true;

function editProfile() {
    if (!savedProfile) return;
    const draft = {};
    const labels = { full_name: "Name", username: "Username", bio: "Bio", about: "About Me", interests: "Interests" };
    for (const [field, label] of Object.entries(labels)) {
        const value = prompt(label + ":", (profileDraft || savedProfile)[field] || "");
        if (value === null) return;
        draft[field] = value;
    }
    profileDraft = { ...savedProfile, ...draft };
    showProfile(profileDraft);
    saveButton.disabled = false;
}

async function saveChanges() {
    if (saveButton.disabled || !profileDraft) return;
    const changes = {};
    for (const field of Object.keys(profileFields)) {
        if ((savedProfile[field] || "") !== profileDraft[field]) changes[field] = profileDraft[field];
    }
    if (!Object.keys(changes).length) {
        profileDraft = undefined;
        saveButton.disabled = true;
        return;
    }
    editButton.disabled = true;
    saveButton.disabled = true;
    try {
        savedProfile = await api("/users/me", { method: "PATCH", data: changes });
        profileDraft = undefined;
        showProfile(savedProfile);
        alert("Profile saved.");
    } catch (error) {
        reportError(error);
        saveButton.disabled = false;
    } finally {
        editButton.disabled = false;
    }
}

if (requireSession()) {
    api("/users/me").then((profile) => {
        savedProfile = profile;
        showProfile(profile);
        editButton.disabled = false;
    }).catch(reportError);
}
