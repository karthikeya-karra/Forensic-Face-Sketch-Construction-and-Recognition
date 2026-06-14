document.addEventListener('DOMContentLoaded', function () {

    const canvas = new fabric.Canvas('sketchCanvas');
    let metadata = {};
    let metadataReady = false;
    let pendingFeatures = null;
    let pendingConfidence = null;

    // -----------------------------
    // LOAD METADATA
    // -----------------------------
    fetch("/static/sketch_parts/metadata.json")
        .then(res => res.json())
        .then(data => {
            metadata = data;
            metadataReady = true;
            console.log("Metadata loaded");
            if (pendingFeatures) {
                applyFeatures(pendingFeatures, pendingConfidence);
                pendingFeatures = null;
                pendingConfidence = null;
            }
        })
        .catch(err => console.error("Metadata load error:", err));


    // -----------------------------
    // CANVAS CENTER ANCHOR
    // -----------------------------
    const ANCHOR_X = canvas.width / 2;
    const ANCHOR_Y = canvas.height / 2;

    const POSITIONS = {
        face:     { left: ANCHOR_X, top: ANCHOR_Y + 30,  scaleX: 0.55, scaleY: 0.60, z: 0 },
        hair:     { left: ANCHOR_X, top: ANCHOR_Y - 110, scaleX: 0.62, scaleY: 0.55, z: 1 },
        eyebrows: { left: ANCHOR_X, top: ANCHOR_Y - 55,  scaleX: 0.42, scaleY: 0.42, z: 2 },
        eyes:     { left: ANCHOR_X, top: ANCHOR_Y - 30,  scaleX: 0.40, scaleY: 0.40, z: 3 },
        nose:     { left: ANCHOR_X, top: ANCHOR_Y + 35,  scaleX: 0.28, scaleY: 0.30, z: 4 },
        mouth:    { left: ANCHOR_X, top: ANCHOR_Y + 90,  scaleX: 0.35, scaleY: 0.35, z: 5 },
        beard:    { left: ANCHOR_X, top: ANCHOR_Y + 140, scaleX: 0.45, scaleY: 0.45, z: 6 },
    };


    // -----------------------------
    // TAG MAPPING
    // -----------------------------
    const tagMap = {
        "face_long":   ["long", "narrow", "sharp"],
        "face_round":  ["round", "wide", "soft"],
        "face_oval":   ["oval", "medium"],
        "eyes_small":  ["small"],
        "eyes_big":    ["big", "round"],
        "nose_sharp":  ["sharp"],
        "nose_wide":   ["wide"],
        "mouth_thin":  ["thin"],
        "mouth_thick": ["thick"],
        "hair_short":  ["short"],
        "hair_long":   ["long", "wavy"],
        "hair_bald":   ["bald"],
        "beard_full":  ["beard"],
        "beard_none":  null
    };


    // -----------------------------
    // SMART IMAGE SELECTION
    // -----------------------------
    function selectImage(feature, value) {

        if (!metadata[feature]) {
            console.warn("No metadata for feature:", feature);
            return null;
        }

        if (value === "beard_none") return null;

        const items = metadata[feature];
        const tags = tagMap[value] || null;
        let matches = [];

        if (tags) {
            matches = items.filter(item =>
                item.tags.some(t => tags.includes(t))
            );
        }

        if (matches.length === 0) {
            console.warn("No tag match for", value, "- using random fallback");
            matches = items;
        }

        const selected = matches[Math.floor(Math.random() * matches.length)];
        console.log("Selected for", feature, ":", selected.file);
        return selected.file;
    }


    // -----------------------------
    // LOAD IMAGE PROMISE
    // -----------------------------
    function loadImagePromise(imagePath, settings) {
        return new Promise((resolve) => {
            fabric.Image.fromURL(imagePath, function (img) {
                if (!img) {
                    console.error("Failed to load:", imagePath);
                    resolve(null);
                    return;
                }
                img.set({
                    left:       settings.left,
                    top:        settings.top,
                    scaleX:     settings.scaleX,
                    scaleY:     settings.scaleY,
                    originX:    'center',
                    originY:    'center',
                    selectable: true,
                    opacity:    1
                });
                resolve({ img: img, z: settings.z });
            }, { crossOrigin: 'anonymous' });
        });
    }


    // -----------------------------
    // APPLY FEATURES (AI)
    // -----------------------------
    async function applyFeatures(features, confidence) {

        canvas.clear();

        const drawOrder = ['face', 'hair', 'eyebrows', 'eyes', 'nose', 'mouth', 'beard'];
        const sortedFeatures = drawOrder.filter(f => features[f]);

        const promises = sortedFeatures.map(feature => {
            const value = features[feature];
            const relativePath = selectImage(feature, value);
            if (!relativePath) return Promise.resolve(null);

            const imagePath = '/static/sketch_parts/' + relativePath;
            const settings = POSITIONS[feature] || POSITIONS.face;

            return loadImagePromise(imagePath, settings).then(result => {
                if (result) result.feature = feature;
                return result;
            });
        });

        const results = await Promise.all(promises);

        results
            .filter(r => r !== null)
            .sort((a, b) => a.z - b.z)
            .forEach(function(item) {
                canvas.add(item.img);
                canvas.moveTo(item.img, item.z);
            });

        canvas.renderAll();
        console.log("Canvas rendered with", results.filter(r => r).length, "parts");
    }


    // -----------------------------
    // BUTTON: GENERATE
    // -----------------------------
    const btn = document.getElementById("generateBtn");

    if (btn) {
        btn.addEventListener("click", function () {

            const text = document.getElementById("descriptionInput").value.trim();
            if (!text) return;

            document.getElementById("aiOutput").innerText = "Thinking...";

            fetch("/chatbot_sketch", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ description: text })
            })
            .then(res => res.json())
            .then(data => {
                console.log("AI response:", data);

                document.getElementById("aiOutput").innerText =
                    "AI selected: " + JSON.stringify(data.features);

                if (!metadataReady) {
                    pendingFeatures = data.features;
                    pendingConfidence = data.confidence;
                } else {
                    applyFeatures(data.features, data.confidence);
                }
            })
            .catch(err => {
                console.error("AI error:", err);
                document.getElementById("aiOutput").innerText = "Error contacting AI";
            });
        });
    }


    // -----------------------------
    // MANUAL CLICK SUPPORT
    // -----------------------------
    document.querySelectorAll('.part-img').forEach(function(img) {
        img.addEventListener('click', function () {

            const partSrc = this.dataset.part;

            let feature = 'face';
            const pathLower = partSrc.toLowerCase();
            if (pathLower.includes('hair'))     feature = 'hair';
            if (pathLower.includes('eyebrow'))  feature = 'eyebrows';
            if (pathLower.includes('eye'))      feature = 'eyes';
            if (pathLower.includes('nose'))     feature = 'nose';
            if (pathLower.includes('mouth'))    feature = 'mouth';
            if (pathLower.includes('mustach'))  feature = 'beard';
            if (pathLower.includes('head'))     feature = 'face';

            const settings = POSITIONS[feature] || POSITIONS.face;

            fabric.Image.fromURL(partSrc, function (oImg) {
                oImg.set({
                    left:       settings.left,
                    top:        settings.top,
                    scaleX:     settings.scaleX,
                    scaleY:     settings.scaleY,
                    selectable: true,
                    originX:    'center',
                    originY:    'center',
                    opacity:    1
                });
                canvas.add(oImg);
                canvas.setActiveObject(oImg);
                canvas.renderAll();
            });
        });
    });


    // -----------------------------
    // CONTROLS
    // -----------------------------
    document.getElementById("bringForwardBtn").onclick = function() {
        var obj = canvas.getActiveObject();
        if (obj) { canvas.bringForward(obj); canvas.renderAll(); }
    };

    document.getElementById("sendBackwardBtn").onclick = function() {
        var obj = canvas.getActiveObject();
        if (obj) { canvas.sendBackwards(obj); canvas.renderAll(); }
    };

    document.getElementById("deleteBtn").onclick = function() {
        var obj = canvas.getActiveObject();
        if (obj) { canvas.remove(obj); canvas.renderAll(); }
    };

    document.getElementById("downloadBtn").onclick = function() {
        var link = document.createElement("a");
        link.download = "sketch.png";
        link.href = canvas.toDataURL();
        link.click();
    };

});