/// All words of the page. Each is a fact from README.md, docs/GUIDE.md, docs/STATUS.md or CHANGELOG.md: change it there
/// first. How they are drawn is in sections/. Text between ` is a command or a key.
export const SOURCE = "https://github.com/R7rainz/vitals"

export const hero = {
  title: ["Keep a pulse", "on every agent."],
  text: "Vitals runs many coding agents in one terminal app, and shows who works, who is done and who needs you.",
  means: "Each line is an agent, and its light moves on with every step it finishes. A warm light means it waits for you.",
}

export const split = {
  title: ["Say it once.", "They split the work."],
  text: "Write `/team` in front of a task. One agent leads: it plans the parts, starts helpers for them and checks the result. When one needs you, its line stands still with a warm light at the end, and the others go on.",
  facts: [
    ["A branch of its own", "Two agents in one folder could overwrite each other. So a helper can work on a Git branch of its own."],
    ["Open any of them", "Every helper is a chat. Read its commands and changes, and write to it in the middle of its work."],
    ["Lead and helpers, no deeper", "Up to 8 helpers of one lead work at once, and none of them starts helpers. Stop the lead, and they stop too."],
  ],
}

export const film = {
  title: "The same in your terminal.",
  text: "The helpers stand at the top, each with what it does now and how far it is. `Tab` goes to the one that asks. You say yes, and all of them go on.",
  note: "This is the real app. The agents in it follow a script, so that the recording is short.",
  alt: "One message is typed, and the agent starts four helpers. They stand at the top with what they do and how far they are, such as 2 of 5. One asks in orange whether it may change two old tests, gets a yes, and all go on.",
}

export const proof = {
  title: "“Done” is only the agent’s word.",
  text: "Each column here is one step of its work, higher when it took longer. In the app `Ctrl+O` lists them all: the command, the lines that changed and what came out.",
  tools: [
    ["/check", "Vitals runs the command that proves work in your project, such as npm test, after each turn with changes. Failed work goes back to the agent, up to 3 times."],
    ["/review", "A second agent, which did not do the work, reads the changes and looks for faults."],
    ["/undo", "Takes back the files a message changed. Your branch and what you staged stay as they are. It needs a Git project, and it cannot take back what a command did elsewhere."],
  ],
}

export const modes = {
  title: "You say how much it may do.",
  text: "`Shift+Tab` changes the mode of a chat. No agent has a tool for that.",
  all: [
    { name: "auto", text: "Works by itself, with your rights. New chats start like this until you choose another mode." },
    { name: "plan", text: "Reads, searches and thinks, and changes nothing. Your yes to its plan starts the work." },
    { name: "ask", text: "Waits for your yes before each file it changes and each command it runs. Right for a live server, and too many questions for an hour of work." },
  ],
}

export const on = {
  title: "The work goes on.",
  all: [
    ["You close the app", "Agents keep working. The chat is there when you come back."],
    ["An account reaches its limit", "The next one in your order takes over, a Claude Code login or an API key. When all are used up, the work waits and goes on by itself as soon as one is free."],
    ["The computer stops", "Every step is on the disk when it happens. One key lets a cut-off agent go on from the last finished one."],
    ["You need it in 20 minutes", "`/remind 20m check whether the build passed`"],
    ["You need it every morning", "`/automate every weekday at 9 look at new issues and sort them`"],
  ],
  note: "The last two need Vitals to be running. It keeps running when you close the app.",
}

export const old = {
  title: "Your old chats come along.",
  text: "`/resume` shows the chats of the folder you are in, also those from jcode and Claude Code. `Tab` shows all folders. Press Enter on one of theirs: Vitals makes a copy with its history, and you write the next message. The original stays as it is.",
  note: "The copy starts in ask, because text in an old chat could give orders. When a part of it is missing, the chat says so.",
}

export const computer = {
  title: "Your own programs go first.",
  text: "When the computer is busy, no agent stops for that. They all go on, behind your own programs. One that is done is a file on the disk without a process. A Mac with its lid open stays awake while an agent works.",
}

/// A few of config/themes.blood, with the colours from there. A test compares them, and counts all.
export const themes = {
  title: "Fourteen looks, or your own.",
  text: "`/theme` shows each of them on the whole app while you choose, also catppuccin, dracula, onedark, rosepine, kanagawa and solarized. You can set single colours too, or tell an agent: “take the nord theme”.",
  all: [
    { name: "gruvbox", accent: "#B8BB26", need: "#FABD2F", background: "#282828", text: "#EBDBB2", strong: "#FBF1C7", soft: "#928374" },
    { name: "mint", accent: "#83E8C3", need: "#FFB066", background: "#000000", text: "#E3E5E7", strong: "#FFFFFF", soft: "#7B7D82" },
    { name: "tokyonight", accent: "#7AA2F7", need: "#FF9E64", background: "#1A1B26", text: "#C0CAF5", strong: "#FFFFFF", soft: "#737AA2" },
    { name: "nord", accent: "#88C0D0", need: "#EBCB8B", background: "#2E3440", text: "#D8DEE9", strong: "#FFFFFF", soft: "#7B88A1" },
    { name: "light", accent: "#006C4D", need: "#A06000", background: "#FFFFFF", text: "#24272B", strong: "#000000", soft: "#656970" },
  ],
}

export const early = {
  title: "Vitals is early.",
  text: "It was made with the help of AI agents. Expect faults, and keep your work in Git. An agent works with your rights, in your folders. Vitals is not a sandbox, so use one for code you do not trust.",
  open: "Not proven yet",
  list: [
    "Linux by hand. The tests pass there, but nobody has used it.",
    "Plan and ask in long work. We tried each of them once, on small tasks.",
    "API keys with a real provider. They work with a made-up one.",
    "The move from one real Claude Code login to another, and a real login from inside the app.",
    "The update from one release to the next.",
    "Going on after the power was really cut.",
    "Automations through a whole night.",
    "Its safety, by somebody from outside.",
  ],
  links: [["What works, and how it was checked", SOURCE + "/blob/main/docs/STATUS.md"], ["What we attacked, and what we did not", SOURCE + "/blob/main/SECURITY.md"]],
}

export const start = {
  title: "Open a project and type vitals.",
  text: "This line checks the download and puts two programs into `~/.local/bin`, nothing else. The first start says whether you are logged in, and helps when you are not.",
  need: "You need a Mac with Apple silicon and macOS 15 or newer, or Linux with glibc 2.34 or newer, such as Ubuntu 22.04. Also Git, and one of these: a Claude login, which needs Claude Code, or an API key, which does not.",
  guide: "Read the guide",
}

export const credits = {
  title: "Whose work this is",
  all: [
    ["Vitals", "Made by [R7rainz](https://github.com/R7rainz) with the help of AI agents, and written in [Blood](https://blood-lang.org)."],
    ["Works with", "With a Claude login, Vitals runs [Claude Code](https://claude.com/product/claude-code). With an API key it does not need it. It is a program you talk to, like Claude Code and [jcode](https://github.com/1jehuang/jcode). It does not belong to Anthropic and is not endorsed by it."],
    ["This page", "[three.js](https://threejs.org), [GSAP](https://gsap.com), [React](https://react.dev), [Tailwind CSS](https://tailwindcss.com) and the icons of [Lucide](https://lucide.dev)."],
    ["Fonts", "[Mona Sans](https://github.com/github/mona-sans) by GitHub and Degarism Studio, [Onest](https://github.com/simpals/onest) by Dmitri Voloshin and Andrey Kudryavtsev, [Geist Mono](https://github.com/vercel/geist-font) by Vercel with [Basement Studio](https://basement.studio). All three under the [SIL Open Font License](https://openfontlicense.org)."],
  ],
}

export const foot = [["Guide", "guide/"], ["Source", SOURCE], ["Open an issue", SOURCE + "/issues"], ["Licences of others", "third-party-notices.txt"]]
