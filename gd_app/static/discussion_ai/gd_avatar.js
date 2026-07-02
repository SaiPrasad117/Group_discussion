// FILE: gd_app/static/discussion_ai/gd_avatar.js

// =====================================================
// MAIN DOCUMENT READY
// =====================================================

// CHANGED:
// This waits until full HTML page loads.

// WHY:
// JavaScript should run only after all HTML elements exist.
document.addEventListener("DOMContentLoaded", function () {

    // =====================================================
    // MAIN PAGE ELEMENTS
    // =====================================================

    // CHANGED:
    // This gets main GD application container.
    const gdApp =
        document.getElementById("gdApp");

    // CHANGED:
    // This stops JavaScript if page is not GD room.
    if (!gdApp) {
        return;
    }

    // CHANGED:
    // This gets discussion id from HTML data attribute.
    const discussionId =
        gdApp.dataset.discussionId;

    // CHANGED:
    // This gets result page URL.
    const resultUrl =
        gdApp.dataset.resultUrl;

    // CHANGED:
    // This gets logged-in user speaker name.
    const userSpeaker =
        gdApp.dataset.userSpeaker || "User";

    // CHANGED:
    // This gets live chat box.
    const chatBox =
        document.getElementById("chatBox");

    // CHANGED:
    // This gets textarea input.
    const userInput =
        document.getElementById("userInput");

    // CHANGED:
    // This gets Send button.
    const sendBtn =
        document.getElementById("sendBtn");

    // CHANGED:
    // This gets Speak button.
    const voiceBtn =
        document.getElementById("voiceBtn");

    // CHANGED:
    // This gets Mute button.
    const muteBtn =
        document.getElementById("muteBtn");

    // CHANGED:
    // This gets Stop Voice button.
    const stopBtn =
        document.getElementById("stopBtn");

    // CHANGED:
    // This gets End GD button.
    const endBtn =
        document.getElementById("endBtn");


    // =====================================================
    // GLOBAL VARIABLES
    // =====================================================

    // CHANGED:
    // This stores mute status.
    let isMuted = false;

    // CHANGED:
    // This prevents duplicate Send requests.
    let isProcessing = false;

    // CHANGED:
    // This stores speech recognition object.
    let recognition = null;

    // CHANGED:
    // This stores microphone listening state.
    let isListening = false;

    // CHANGED:
    // This stores final speech text.
    let finalSpeechText = "";

    // CHANGED:
    // This stores typing animation timers.
    let typingTimers = [];


    // =====================================================
    // SPEAKER CSS CLASS CONVERTER
    // =====================================================

    // CHANGED:
    // This converts speaker name into CSS class name.

    // EXAMPLE:
    // "Participant 1"
    // becomes
    // "participant-1"

    function getSpeakerClass(speaker) {

        // This converts string safely.
        return String(speaker || "unknown")

            // This converts to lowercase.
            .toLowerCase()

            // This converts spaces to hyphen.
            .replace(/\s+/g, "-")

            // This removes special characters.
            .replace(/[^a-z0-9-]/g, "");
    }


    // =====================================================
    // STOP TYPING ANIMATIONS
    // =====================================================

    // CHANGED:
    // This stops all typing intervals.

    // WHY:
    // Stop Voice and End GD should stop typing also.

    function stopTypingAnimations() {

        // This loops all timers.
        typingTimers.forEach(function (timer) {

            // This clears interval.
            clearInterval(timer);
        });

        // This resets timer list.
        typingTimers = [];
    }


    // =====================================================
    // ADD NORMAL USER MESSAGE
    // =====================================================

    // CHANGED:
    // This adds full user message immediately.

    function addMessage(speaker, message) {

        // This creates message container.
        const div =
            document.createElement("div");

        // This creates CSS class.
        const speakerClass =
            getSpeakerClass(speaker);

        // This applies message CSS classes.
        div.className =
            "chat-message message-" + speakerClass;

        // This preserves line breaks.
        const safeMessage =
            String(message || "")
                .replace(/\n/g, "<br>");

        // This inserts HTML.
        div.innerHTML =
            `<strong>${speaker}:</strong> <span>${safeMessage}</span>`;

        // This appends message to chat box.
        chatBox.appendChild(div);

        // This scrolls chat to bottom.
        chatBox.scrollTop =
            chatBox.scrollHeight;
    }


    // =====================================================
    // ADD WORD-BY-WORD MESSAGE
    // =====================================================

    // CHANGED:
    // This displays Moderator/Participants message
    // word by word while speaking.

    function addTypingMessage(speaker, message) {

        // This creates message container.
        const div =
            document.createElement("div");

        // This creates CSS class.
        const speakerClass =
            getSpeakerClass(speaker);

        // This applies CSS classes.
        div.className =
            "chat-message message-" + speakerClass;

        // This creates empty span first.
        div.innerHTML =
            `<strong>${speaker}:</strong> <span></span>`;

        // This appends message to chat.
        chatBox.appendChild(div);

        // This scrolls chat.
        chatBox.scrollTop =
            chatBox.scrollHeight;

        // This gets message span.
        const span =
            div.querySelector("span");

        // CHANGED:
        // This preserves line breaks.
        const preparedText =
            String(message || "")
                .replace(/\n/g, " <br> ");

        // This splits into words.
        const words =
            preparedText
                .split(/\s+/)
                .filter(Boolean);

        // This stores current word index.
        let index = 0;

        // CHANGED:
        // This estimates voice duration.

        // WHY:
        // Typing should complete close to voice completion.

        const estimatedSpeechDuration =
            (words.length / 2.2) * 1000;

        // CHANGED:
        // This calculates dynamic typing speed.
        const typingSpeed =
            Math.max(
                80,
                estimatedSpeechDuration /
                Math.max(words.length, 1)
            );

        // CHANGED:
        // This starts word typing animation.
        const timer = setInterval(function () {

            // This checks remaining words.
            if (index < words.length) {

                // This checks line break.
                if (words[index] === "<br>") {

                    // This inserts line break.
                    span.innerHTML += "<br>";

                } else {

                    // This inserts next word.
                    span.innerHTML +=
                        words[index] + " ";
                }

                // This moves next word.
                index++;

                // This auto-scrolls chat.
                chatBox.scrollTop =
                    chatBox.scrollHeight;

            } else {

                // This stops timer.
                clearInterval(timer);
            }

        }, typingSpeed);

        // This stores timer.
        typingTimers.push(timer);
    }


    // =====================================================
    // CLEAR SPEAKING GLOW
    // =====================================================

    // CHANGED:
    // This removes speaking glow from all avatars.

    function clearSpeakingAvatars() {

        // This loops avatar cards.
        document
            .querySelectorAll(".avatar-card")

            .forEach(function (card) {

                // This removes speaking class.
                card.classList.remove("speaking");
            });
    }


    // =====================================================
    // SET SPEAKING AVATAR
    // =====================================================

    // CHANGED:
    // This highlights current speaker avatar.

    function setSpeakingAvatar(speaker) {

        // This clears old speaking glow.
        clearSpeakingAvatars();

        // This finds avatar by id.
        const avatar =
            document.getElementById(
                "avatar-" + speaker
            );

        // This checks avatar exists.
        if (avatar) {

            // This adds speaking class.
            avatar.classList.add("speaking");
        }
    }


    // =====================================================
    // STOP EVERYTHING
    // =====================================================

    // CHANGED:
    // This stops voice, typing, mic, glow.

    function stopSpeaking() {

        // This stops browser speech.
        window.speechSynthesis.cancel();

        // This stops typing animation.
        stopTypingAnimations();

        // This clears avatar glow.
        clearSpeakingAvatars();

        // This stops microphone.
        if (recognition && isListening) {
            recognition.abort();
        }

        // This resets mic status.
        isListening = false;

        // This resets Speak button.
        voiceBtn.innerText = "🎤 Speak";

        // This resets textarea placeholder.
        userInput.placeholder =
            "Type or speak your GD argument here...";
    }


    // =====================================================
    // SPEAK MESSAGE
    // =====================================================

    // CHANGED:
    // This speaks Moderator/Participant message.

    async function speakMessageAndWait(
        speaker,
        message
    ) {

        // This returns Promise.
        return new Promise(function (resolve) {

            // This skips speech if muted.
            if (isMuted) {
                resolve();
                return;
            }

            // This stops old voice.
            window.speechSynthesis.cancel();

            // This highlights speaker avatar.
            setSpeakingAvatar(speaker);

            // This creates speech object.
            const utterance =
                new SpeechSynthesisUtterance(message);

            // CHANGED:
            // Faster speaking speed.
            utterance.rate = 1.15;

            // This keeps normal pitch.
            utterance.pitch = 1;

            // This gets browser voices.
            const voices =
                window.speechSynthesis.getVoices();

            // This finds English voice.
            const preferredVoice =
                voices.find(function (voice) {

                    return (
                        voice.lang &&
                        voice.lang.includes("en")
                    );
                });

            // This sets selected voice.
            if (preferredVoice) {
                utterance.voice =
                    preferredVoice;
            }

            // This runs after speech completes.
            utterance.onend = function () {

                // This clears glow.
                clearSpeakingAvatars();

                // This resolves Promise.
                resolve();
            };

            // This runs on speech error.
            utterance.onerror = function () {

                // This clears glow.
                clearSpeakingAvatars();

                // This resolves Promise.
                resolve();
            };

            // This starts speech.
            window.speechSynthesis.speak(
                utterance
            );
        });
    }


    // =====================================================
    // SEND USER MESSAGE
    // =====================================================

    // CHANGED:
    // This sends user message to Django backend.

    async function sendUserMessage() {

        // This gets textarea value.
        const message =
            userInput.value.trim();

        // This checks empty message.
        if (!message) {

            alert(
                "No data from user side. Please type or click Speak."
            );

            return;
        }

        // This prevents duplicate requests.
        if (isProcessing) {
            return;
        }

        // This stops mic before sending.
        if (recognition && isListening) {

            recognition.abort();

            isListening = false;
        }

        // This sets processing state.
        isProcessing = true;

        // This disables Send button.
        sendBtn.disabled = true;

        // This displays user message immediately.
        addMessage(userSpeaker, message);

        // This highlights User avatar.
        setSpeakingAvatar(userSpeaker);

        // This removes glow after delay.
        setTimeout(function () {

            clearSpeakingAvatars();

        }, 500);

        // This clears textarea.
        userInput.value = "";

        // This resets speech text memory.
        finalSpeechText = "";

        try {

            // This sends AJAX request to Django.
            const response =
                await fetch("/api/gd-turn/", {

                    method: "POST",

                    headers: {
                        "Content-Type":
                            "application/json",

                        "X-CSRFToken":
                            getCookie("csrftoken")
                    },

                    body: JSON.stringify({

                        discussion_id:
                            discussionId,

                        user_message:
                            message
                    })
                });

            // This reads JSON response.
            const data =
                await response.json();

            // This handles backend error.
            if (data.error) {

                alert(data.error);

                isProcessing = false;

                sendBtn.disabled = false;

                return;
            }

            // This handles stop/end response.
            if (data.stopped) {

                stopSpeaking();

                window.location.href =
                    data.redirect_url ||
                    resultUrl;

                return;
            }

            // CHANGED:
            // This displays AI replies one-by-one.

            for (
                const msg of data.messages || []
            ) {

                // This displays typing effect.
                addTypingMessage(
                    msg.speaker,
                    msg.message
                );

                // This speaks current message.
                await speakMessageAndWait(
                    msg.speaker,
                    msg.message
                );
            }

        } catch (error) {

            // This shows frontend/network error.
            alert("Error: " + error);
        }

        // This resets processing state.
        isProcessing = false;

        // This enables Send button.
        sendBtn.disabled = false;
    }


    // =====================================================
    // END GD
    // =====================================================

    // CHANGED:
    // This ends group discussion.

    async function endDiscussion() {

        // This stops voice and typing.
        stopSpeaking();

        // This disables End button.
        endBtn.disabled = true;

        // This changes button text.
        endBtn.innerText = "Ending...";

        try {

            // This sends end request.
            const response =
                await fetch("/api/end-gd/", {

                    method: "POST",

                    headers: {
                        "Content-Type":
                            "application/json",

                        "X-CSRFToken":
                            getCookie("csrftoken")
                    },

                    body: JSON.stringify({

                        discussion_id:
                            discussionId
                    })
                });

            // This reads response.
            const data =
                await response.json();

            // This redirects to result page.
            if (data.redirect_url) {

                window.location.href =
                    data.redirect_url;
            }

        } catch (error) {

            // This shows error.
            alert("Error while ending GD");

            // This re-enables button.
            endBtn.disabled = false;

            // This resets text.
            endBtn.innerText = "End GD";
        }
    }


    // =====================================================
    // CSRF TOKEN
    // =====================================================

    // CHANGED:
    // This gets CSRF token from browser cookie.

    function getCookie(name) {

        // This stores cookie value.
        let cookieValue = null;

        // This checks cookies exist.
        if (
            document.cookie &&
            document.cookie !== ""
        ) {

            // This splits all cookies.
            const cookies =
                document.cookie.split(";");

            // This loops cookies.
            for (
                let i = 0;
                i < cookies.length;
                i++
            ) {

                // This trims spaces.
                const cookie =
                    cookies[i].trim();

                // This checks matching name.
                if (
                    cookie.substring(
                        0,
                        name.length + 1
                    ) ===
                    name + "="
                ) {

                    // This decodes cookie.
                    cookieValue =
                        decodeURIComponent(
                            cookie.substring(
                                name.length + 1
                            )
                        );

                    break;
                }
            }
        }

        // This returns cookie value.
        return cookieValue;
    }


    // =====================================================
    // MICROPHONE SPEECH
    // =====================================================

    // CHANGED:
    // This starts browser microphone.

    function startMic() {

        // This gets SpeechRecognition API.
        const SpeechRecognition =

            window.SpeechRecognition ||

            window.webkitSpeechRecognition;

        // This checks browser support.
        if (!SpeechRecognition) {

            alert(
                "Use Chrome or Edge browser."
            );

            return;
        }

        // This stops mic if already active.
        if (isListening) {

            stopSpeaking();

            return;
        }

        // This creates recognition object.
        recognition =
            new SpeechRecognition();

        // This sets English language.
        recognition.lang = "en-US";

        // This keeps listening continuously.
        recognition.continuous = true;

        // This gives live interim text.
        recognition.interimResults = true;

        // This limits alternatives.
        recognition.maxAlternatives = 1;

        // This stores current textarea text.
        finalSpeechText =
            userInput.value.trim();

        // This runs when mic starts.
        recognition.onstart = function () {

            // This sets listening true.
            isListening = true;

            // This highlights User avatar.
            setSpeakingAvatar(userSpeaker);

            // This changes button text.
            voiceBtn.innerText =
                "Listening...";

            // This updates placeholder.
            userInput.placeholder =
                "Listening... speak now";
        };

        // This runs when speech comes.
        recognition.onresult = function (
            event
        ) {

            // This stores temporary text.
            let interimText = "";

            // This loops speech results.
            for (
                let i = event.resultIndex;
                i < event.results.length;
                i++
            ) {

                // This gets speech text.
                const text =
                    event.results[i][0]
                        .transcript
                        .trim();

                // This checks final speech.
                if (
                    event.results[i].isFinal
                ) {

                    // This stores final speech.
                    finalSpeechText =

                        (
                            finalSpeechText +
                            " " +
                            text
                        ).trim();

                } else {

                    // This stores live interim speech.
                    interimText =

                        (
                            interimText +
                            " " +
                            text
                        ).trim();
                }
            }

            // This updates textarea live.
            userInput.value =

                (
                    finalSpeechText +
                    " " +
                    interimText
                )

                    .replace(/\s+/g, " ")

                    .trim();
        };

        // This runs on mic error.
        recognition.onerror = function () {

            // This resets listening state.
            isListening = false;

            // This clears glow.
            clearSpeakingAvatars();

            // This resets button text.
            voiceBtn.innerText =
                "🎤 Speak";
        };

        // This runs when mic stops.
        recognition.onend = function () {

            // This resets listening state.
            isListening = false;

            // This clears glow.
            clearSpeakingAvatars();

            // This resets button text.
            voiceBtn.innerText =
                "🎤 Speak";
        };

        // This starts microphone.
        recognition.start();
    }


    // =====================================================
    // WINDOW EVENTS
    // =====================================================

    // CHANGED:
    // This stops voice before refresh/back.
    window.addEventListener(
        "beforeunload",
        function () {

            stopSpeaking();
        }
    );

    // CHANGED:
    // This stops voice when tab hidden.
    document.addEventListener(
        "visibilitychange",
        function () {

            if (document.hidden) {

                stopSpeaking();
            }
        }
    );

    // CHANGED:
    // This stops voice before navigation.
    document
        .querySelectorAll("a")

        .forEach(function (link) {

            link.addEventListener(
                "click",
                function () {

                    stopSpeaking();
                }
            );
        });


    // =====================================================
    // BUTTON EVENTS
    // =====================================================

    // Send button click.
    sendBtn.addEventListener(
        "click",
        sendUserMessage
    );

    // Enter key send.
    userInput.addEventListener(
        "keydown",
        function (event) {

            if (
                event.key === "Enter" &&
                !event.shiftKey
            ) {

                event.preventDefault();

                sendUserMessage();
            }
        }
    );

    // Speak button click.
    voiceBtn.addEventListener(
        "click",
        startMic
    );

    // Stop Voice button click.
    stopBtn.addEventListener(
        "click",
        stopSpeaking
    );

    // End GD button click.
    endBtn.addEventListener(
        "click",
        endDiscussion
    );

    // =====================================================
    // MUTE BUTTON
    // =====================================================

    muteBtn.addEventListener(
        "click",
        function () {

            // This toggles mute state.
            isMuted = !isMuted;

            // This checks muted.
            if (isMuted) {

                // This stops voice.
                stopSpeaking();

                // This changes button text.
                muteBtn.innerText =
                    "🔇 Unmute";

            } else {

                // This restores button text.
                muteBtn.innerText =
                    "🔊 Mute";
            }
        }
    );


    // =====================================================
    // MODERATOR OPENING MESSAGE
    // =====================================================

    // CHANGED:
    // This converts first Moderator message
    // into word-by-word speaking effect.

    const firstMessage =

        chatBox.querySelector(
            ".chat-message span"
        );

    // This checks opening exists.
    if (firstMessage) {

        // This gets opening text.
        const openingText =
            firstMessage.innerText;

        // This gets first message div.
        const firstChatMessage =
            firstMessage.closest(
                ".chat-message"
            );

        // This removes existing full message.
        if (firstChatMessage) {

            firstChatMessage.remove();
        }

        // This adds typing effect.
        addTypingMessage(
            "Moderator",
            openingText
        );

        // This speaks Moderator opening.
        speakMessageAndWait(
            "Moderator",
            openingText
        );
    }

});