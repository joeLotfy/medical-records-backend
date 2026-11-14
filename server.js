import { GoogleGenAI, Type } from "@google/genai";
import express from "express"


const app = express();

//base64 will use much more than express's default 100kb limit
app.use(express.json({ limit: "25mb" }));

const ai = new GoogleGenAI({ apiKey: process.env.GEMINI_API_KEY });
const APP_API_KEY= process.env.APP_API_KEY;

const PROMPT =
    "Extract ALL text from this document exactly as written. " +
    "Also identify the document type, date, and any doctor or facility named. " +
    "If a field is not present, use an empty string."
;

//models to try in order
const MODELS = ["gemini-3.6-flash", "gemini-3.5-flash-lite"];

const RETRYABLE_ERROR_STATUS = [429,500,503,504];
const MAX_ATTEMPTS = 3;     //per model

const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

const EXTRACTION_CONFIG = {
    responseMimeType: "application/json",
    responseSchema: {
        type: Type.OBJECT,
        properties: {
            documentType: { type: Type.STRING },
            date: { type: Type.STRING },
            provider: { type: Type.STRING },
            language: { type: Type.STRING },
            fullText: { type: Type.STRING },
        },
        required: ["documentType", "fullText"],
    },
}

async function generateWithRetry(mimeType, base64){
    let lastError;

    for (const model of MODELS){
        for(let attempt = 1; attempt <= MAX_ATTEMPTS; attempt++){
            try {
                return await ai.models.generateContent({
                    model,
                    contents: [
                        { inlineData: {mimeType, data: base64} },
                        {text: PROMPT},
                    ],
                    config: EXTRACTION_CONFIG,
                });
            } catch (err) {
                lastError = err;

                if(!RETRYABLE_ERROR_STATUS.includes(err.status)) throw err;

                console.warn(`${model} attempt ${attempt} failed with ${err.status}: ${err}`);

                if (attempt < MAX_ATTEMPTS) {
                    await sleep(1000 * 2 ** (attempt - 1) + Math.random() * 500);
                }
            }
        }

        //all attempts for this model failed, we move to next model
        console.warn(`Giving up on ${model}, tring next model if there is any`);
    }
    //every model and every attempt failed
    throw lastError;
}

//health check + a wake up call
app.get("/", (req, res) => res.send("ok"));

//the real endpoint //recieves a file, returns  extracted json
app.post("/extract", async (req, res) => {

    //temp protection, add proper user auth later
    if (APP_API_KEY && req.get("x-api-key") !== APP_API_KEY){
        return res.status(401).json({ error: "unathenticated" });
    }

    const { mimeType, base64 } = req.body;
    if(!mimeType || !base64)
        return res.status(400).json({ error: "mimType and base64 are required!" })
    ;
    
    try {
        //make the response
        const response = await generateWithRetry(mimeType, base64);

        //respons.text is a json string; turn it into an object and send it back.
        res.json(JSON.parse(response.text));
    } catch (error) {
        
        console.error("Extraction failed: ", error);
        res.status(500).json({ error: "extraction_failed" });
    }
});

//render tells the app which port to use via the PORT variable
const port = process.env.PORT || 3000;
app.listen(port, () => console.log(`Server running on port ${port}`));