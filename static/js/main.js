document.getElementById("btn").addEventListener("click", startProcess);

async function startProcess() {
    const url = document.getElementById("url").value;

    const btn = document.getElementById("btn");
    const loader = document.getElementById("loader");
    const resultBox = document.getElementById("result");

    const step1 = document.getElementById("step1");
    const step2 = document.getElementById("step2");
    const step3 = document.getElementById("step3");

    // Reset UI
    resultBox.style.display = "none";
    resultBox.innerText = "";

    step1.classList.remove("active");
    step2.classList.remove("active");
    step3.classList.remove("active");

    // Instant feedback (fake)
    loader.style.display = "block";
    btn.classList.add("loading");
    step1.classList.add("active");

    try {
        // Start job
        const res = await fetch("/start", {
            method: "POST",
            headers: {
                "Content-Type": "application/x-www-form-urlencoded"
            },
            body: "url=" + encodeURIComponent(url)
        });

        const data = await res.json();
        const jobId = data.job_id;

        // Poll backend (real updates)
        const interval = setInterval(async () => {
            const s = await fetch(`/status/${jobId}`);
            const statusData = await s.json();

            const state = statusData.status;

            if (state === "downloading") {
                step1.classList.add("active");
            }

            if (state === "extracting") {
                step2.classList.add("active");
            }

            if (state === "transcribing") {
                step3.classList.add("active");
            }

            if (state === "done") {
                clearInterval(interval);

                loader.style.display = "none";
                btn.classList.remove("loading");

                resultBox.innerText = statusData.result;
                resultBox.style.display = "block";
            }

            if (state === "error") {
                clearInterval(interval);

                loader.style.display = "none";
                btn.classList.remove("loading");

                resultBox.innerText = "Error: " + statusData.result;
                resultBox.style.display = "block";
            }

        }, 1000);

    } catch (err) {
        loader.style.display = "none";
        btn.classList.remove("loading");
        alert("Something went wrong");
    }
}