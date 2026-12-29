const GSTREAMER_PIPELINE = [
  "filesrc location=",
  "h264parse",
  "v4l2slh264dec",
  "videoconvert",
  "waylandsink"
];

export function getMediaBackend() {
  return {
    name: "gstreamer",
    decoder: "v4l2slh264dec",
    codec: "H264",
    output: "NV12",
    sink: "waylandsink",
    hardwareAcceleration: true
  };
}

export function getSupportedCodecs() {
  return ["video/h264"];
}
