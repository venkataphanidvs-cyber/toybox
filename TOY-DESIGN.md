# ToyBox AI custom toy design studio

React posts a text-only toy idea to /api/toy-design. The server returns a PNG.
The application does not save prompts or generated images. Do not enter personal
information; requests are sent to OpenAI for generation.

Local: disabled by default; Development + loopback + explicit
ToyDesign__EnablePaidGeneration=true + process-only OPENAI_API_KEY. Five attempts
per process, even when the provider fails.

Hosted demo: disabled by default. Explicit ToyDesign__EnablePublicGeneration=true
and a restricted OPENAI_API_KEY stored ONLY as a server-side Render secret are
required. The public endpoint atomically reserves one of ten shared lifetime
attempts in the dedicated PostgreSQL toy_design_demo_quota table before calling
OpenAI. Failures count, and restarting or redeploying never resets the counter.
No quota reservation means no API call. The storefront data is unchanged.
Anyone with the demo URL may use the shared allowance. Switch the flag off or
remove the secret to disable generation. Use a separate limited, expiring key,
prepaid credits and auto-reload off. Never publish the key in the source.

Model: gpt-image-2.6-flare, low quality, one 1024 x 1024 PNG, automatic moderation.
