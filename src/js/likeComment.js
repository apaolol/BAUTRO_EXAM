const originalCards = Array.from(document.querySelectorAll(".feed-post"));
const cardTemplates = new Map(originalCards.map((card) => [
    new URL(card.querySelector("img").src).pathname, card.cloneNode(true),
]));

function showLikes(button, result) {
    button.dataset.liked = String(result.liked_by_me);
    button.setAttribute("aria-pressed", String(result.liked_by_me));
    button.textContent = result.liked_by_me ? "❤️ Liked" : "❤️ Like";
    const count = button.nextElementSibling;
    count.dataset.count = result.like_count;
    count.textContent = result.like_count + (result.like_count === 1 ? " like" : " likes");
}

function postCard(post) {
    const cover = localImage(post.image_url);
    const matchingCard = cardTemplates.get(cover);
    const card = (matchingCard || originalCards[0]).cloneNode(true);
    card.dataset.postId = post.id;

    const image = card.querySelector("img");
    if (cover) {
        image.src = cover;
        image.alt = post.title;
    } else {
        image.remove();
    }

    const author = card.querySelector("h3 a");
    author.textContent = "@" + post.author.username;
    author.href = "otherProfile.html?id=" + post.author.id;

    const [title, rating] = card.querySelectorAll("h2");
    title.textContent = post.title;
    rating.hidden = post.rating === null;
    rating.textContent = post.rating === null ? "" : "⭐ " + post.rating + "/10";

    const [album, review, actions] = card.querySelectorAll(":scope > div > p");
    if (!matchingCard) album.hidden = true;
    review.textContent = post.body;
    const [likeButton, commentButton] = actions.querySelectorAll("button");
    likeButton.disabled = false;
    commentButton.disabled = false;
    showLikes(likeButton, post);
    return card;
}

async function likePost(button) {
    const id = button.closest(".feed-post").dataset.postId;
    if (!id || button.disabled) return;
    button.disabled = true;
    try {
        const method = button.dataset.liked === "true" ? "DELETE" : "PUT";
        showLikes(button, await api("/posts/" + id + "/like", { method }));
    } catch (error) {
        reportError(error);
    } finally {
        button.disabled = false;
    }
}

function commentPost(button) {
    const card = button.closest(".feed-post");
    const id = card.dataset.postId;
    if (!id) return;
    const existing = card.querySelector(".comments-panel");
    if (existing) {
        existing.hidden = !existing.hidden;
        button.setAttribute("aria-expanded", String(!existing.hidden));
        if (!existing.hidden) existing.querySelector("textarea").focus();
        return;
    }

    const path = "/posts/" + id + "/comments";
    const panel = document.createElement("section");
    panel.className = "comments-panel";
    panel.id = "comments-" + id;
    panel.setAttribute("aria-label", "Comments");
    button.setAttribute("aria-controls", panel.id);
    button.setAttribute("aria-expanded", "true");
    const list = document.createElement("ul");
    const status = document.createElement("p");
    status.setAttribute("role", "status");
    const more = document.createElement("button");
    more.type = "button";
    more.textContent = "Load more comments";

    const form = document.createElement("form");
    const label = document.createElement("label");
    const input = document.createElement("textarea");
    const submit = document.createElement("button");
    const cancel = document.createElement("button");
    input.required = true;
    input.maxLength = 4000;
    input.rows = 3;
    submit.textContent = "Post comment";
    cancel.type = "button";
    cancel.textContent = "Cancel reply";
    let parentId = null;
    let offset = 0;
    const seen = new Map();

    function selectReply(comment) {
        parentId = comment?.id ?? null;
        label.firstChild.textContent = comment ? "Reply to @" + comment.author.username : "Add a comment";
        submit.textContent = comment ? "Post reply" : "Post comment";
        cancel.hidden = !comment;
    }

    function appendComment(comment) {
        if (seen.has(comment.id)) return;
        const row = document.createElement("li");
        const author = document.createElement("strong");
        const parent = seen.get(comment.parent_id);
        const body = document.createElement("div");
        const like = document.createElement("button");
        const reply = document.createElement("button");
        author.textContent = "@" + comment.author.username + (comment.parent_id
            ? " in reply to " + (parent ? "@" + parent.author.username : "comment #" + comment.parent_id)
            : "");
        body.textContent = comment.body;
        like.type = reply.type = "button";
        reply.textContent = "Reply";
        reply.addEventListener("click", () => {
            selectReply(comment);
            input.focus();
        });
        function renderLikes() {
            like.textContent = (comment.liked_by_me ? "Unlike" : "Like") + " (" + comment.like_count + ")";
            like.setAttribute("aria-pressed", String(comment.liked_by_me));
        }
        like.addEventListener("click", async () => {
            like.disabled = true;
            try {
                Object.assign(comment, await api("/comments/" + comment.id + "/like", {
                    method: comment.liked_by_me ? "DELETE" : "PUT",
                }));
                renderLikes();
            } catch (error) {
                status.textContent = error.message;
            } finally {
                like.disabled = false;
            }
        });
        renderLikes();
        row.append(author, body, like, " ", reply);
        list.append(row);
        seen.set(comment.id, comment);
    }

    async function loadComments() {
        more.disabled = true;
        status.textContent = "Loading comments…";
        try {
            const page = await api(path + "?offset=" + offset);
            page.items.forEach(appendComment);
            offset += page.items.length;
            more.hidden = page.items.length < page.limit;
            status.textContent = seen.size ? "" : "No comments yet.";
        } catch (error) {
            status.textContent = error.message;
            more.hidden = false;
        } finally {
            more.disabled = false;
        }
    }

    form.addEventListener("submit", async (event) => {
        event.preventDefault();
        if (submit.disabled || !input.value.trim()) return;
        submit.disabled = true;
        try {
            const comment = await api(path, {
                method: "POST", data: { body: input.value, parent_id: parentId },
            });
            appendComment(comment);
            input.value = "";
            selectReply(null);
            status.textContent = comment.parent_id ? "Reply posted." : "Comment posted.";
        } catch (error) {
            status.textContent = error.message;
        } finally {
            submit.disabled = false;
        }
    });
    cancel.addEventListener("click", () => {
        selectReply(null);
        input.focus();
    });
    more.addEventListener("click", loadComments);
    more.hidden = true;
    label.append("Add a comment", input);
    form.append(label, submit, " ", cancel);
    selectReply(null);
    panel.append(list, more, form, status);
    button.parentElement.after(panel);
    loadComments();
    input.focus();
}

function showFeedMessage(message) {
    const card = originalCards[0];
    card.querySelector("img").remove();
    const content = card.lastElementChild;
    const heading = content.querySelector("h2");
    heading.textContent = message;
    heading.setAttribute("role", "status");
    content.replaceChildren(heading);
    originalCards.slice(1).forEach((item) => item.remove());
}

async function loadFeed() {
    const { items } = await api("/posts");
    if (!items.length) {
        showFeedMessage("No posts yet.");
        return;
    }
    originalCards[0].before(...items.map(postCard));
    originalCards.forEach((card) => card.remove());
}

originalCards.forEach((card) => {
    card.querySelectorAll("button").forEach((button) => { button.disabled = true; });
});
if (requireSession()) {
    loadFeed().catch((error) => {
        if (error.message) showFeedMessage(error.message);
    });
}
