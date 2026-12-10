# ekos-witness — the render half in a container.
# Capture (running the product, `witness run`) happens on the host, next to the software being shown;
# shots of web UIs, narration, the review page and the video are made here, on a mounted demo folder.
#
#   docker build -t ekos-witness .                       # with animation (Whisper, ~+1 GB)
#   docker build -t ekos-witness --build-arg WITH_ANIM=0 .
#   docker run --rm -v "$PWD/mydemo:/demo" ekos-witness doctor
#   docker run --rm -v "$PWD/mydemo:/demo" ekos-witness narrate steps/01-intro
#   docker run --rm -v "$PWD/mydemo:/demo" ekos-witness review
#   docker run --rm -v "$PWD/mydemo:/demo" ekos-witness build --name mydemo
#   docker run --rm --network host -v "$PWD/mydemo:/demo" ekos-witness web-shot http://localhost:3000 steps/02-ui/shot-1.png
FROM ubuntu:24.04
ARG WITH_ANIM=1
ARG VOICE=kokoro:am_michael
ENV DEBIAN_FRONTEND=noninteractive PIP_NO_CACHE_DIR=1 \
    WITNESS_HOME=/opt/witness WITNESS_SKILL=/opt/ekos-witness \
    HF_HOME=/opt/witness/hf PLAYWRIGHT_BROWSERS_PATH=/opt/witness/browsers XDG_CACHE_HOME=/opt/witness/cache
RUN apt-get update && apt-get install -y --no-install-recommends \
      python3 python3-venv python3-pip ffmpeg espeak-ng fonts-dejavu-core fonts-ubuntu \
      tesseract-ocr util-linux ca-certificates curl fontconfig libatomic1 \
 && rm -rf /var/lib/apt/lists/*
COPY . /opt/ekos-witness
RUN cd /opt/ekos-witness && rm -f config.env \
 && ./setup.sh --with-deps --offline-fonts $( [ "$WITH_ANIM" = 1 ] && echo --anim ) \
 && chmod -R a+rX /opt/witness /opt/ekos-witness   # non-root runs (-u UID) must read the kit, whatever umask the build context had
# Bake the model weights into the image, so a run needs no network.
RUN t=$(mktemp -d) && echo "Warm up the voice." > $t/narration.txt \
 && VOICE=$VOICE /opt/ekos-witness/scripts/narrate.sh $t \
 && if [ "$WITH_ANIM" = 1 ]; then /opt/witness/venv-anim/bin/whisper $t/narration.wav --model base.en --language en \
      --output_format json --output_dir $t --fp16 False >/dev/null; fi \
 && rm -rf $t && mkdir -p /opt/witness/hf /opt/witness/cache && chmod -R a+rX /opt/witness/hf /opt/witness/cache   # only what this layer adds: a chmod over /opt/witness would copy all of it into this layer
RUN ln -s /opt/ekos-witness/bin/witness /usr/local/bin/witness
ENV DEMO=/demo VOICE=$VOICE HF_HUB_OFFLINE=1
WORKDIR /demo
ENTRYPOINT ["witness"]
CMD ["help"]
