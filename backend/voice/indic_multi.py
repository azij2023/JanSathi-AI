"""Offline inference for the Hindi head of the pinned AI4Bharat 600M ONNX export."""
from hashlib import sha256
import json
from zipfile import ZipFile

import numpy as np
import onnxruntime as ort
import torch


class MultilingualEncoder:
    def __init__(self, assets, rnnt):
        preprocessor = assets / "preprocessor.ts"
        if sha256(preprocessor.read_bytes()).hexdigest() != "57d5f9decd0185e1ae4c3e5ac7dbee1f7a3c25936c9e950db1faa81188693101":
            raise ValueError("Unexpected preprocessor")
        # Read only the window and mel matrix. No TorchScript or pickled code is executed.
        with ZipFile(preprocessor) as archive:
            self.window = torch.frombuffer(bytearray(archive.read("preprocessor/constants/3")), dtype=torch.float32)
            filters = torch.frombuffer(bytearray(archive.read("preprocessor/constants/4")), dtype=torch.float32)
            self.filters = filters.reshape(257, 80)
        self.vocab = json.loads((assets/"vocab.json").read_text(encoding="utf8"))["hi"]
        self.mask = json.loads((assets/"language_masks.json").read_text(encoding="utf8"))["hi"]
        parts = ["rnnt_decoder", "joint_enc", "joint_pred", "joint_pre_net", "joint_post_net_hi"] if rnnt else ["ctc_decoder"]
        self.sessions = {}
        for name in ["encoder", *parts]:
            options = ort.SessionOptions()
            options.intra_op_num_threads = 4 if name == "encoder" else 1
            options.enable_cpu_mem_arena = False
            options.add_session_config_entry("session.disable_prepacking", "1")
            options.add_session_config_entry("session.intra_op.allow_spinning", "0")
            self.sessions[name] = ort.InferenceSession(str(assets/(name+".onnx")), options,
                                                     providers=["CPUExecutionProvider"])

    def encode(self, wav):
        samples = wav - 0.97 * torch.nn.functional.pad(wav[:, :-1], (1, 0))
        spec = torch.stft(samples, 512, 160, 400, self.window, return_complex=True)
        mel = (spec.abs().square().transpose(1, 2) @ self.filters).transpose(1, 2)
        log = (mel + 2**-24).log()
        std = log.var(-1, keepdim=True).clamp_min(2**-24).sqrt()
        signal = (log - log.mean(-1, keepdim=True)) / (std + 1e-5)
        length = torch.tensor([signal.size(-1)])
        encoded, lengths = self.sessions["encoder"].run(["outputs", "encoded_lengths"],
            {"audio_signal": signal.numpy(), "length": length.numpy()})
        return encoded[:, :, :int(lengths[0])]

    def ctc(self, encoded):
        scores = self.sessions["ctc_decoder"].run(["logprobs"], {"encoder_output": encoded})[0]
        return scores[0][:, self.mask].argmax(-1).tolist()

    def rnnt(self, encoded):
        def project(name, tensor):
            return self.sessions[name].run(["output"], {"input": tensor})[0]

        def predict(token, h, c):
            result, _, h, c = self.sessions["rnnt_decoder"].run(
                ["outputs", "prednet_lengths", "states", "162"],
                {"targets": np.array([[token]], dtype=np.int32), "target_length": np.ones(1, dtype=np.int32),
                 "states.1": h, "onnx::Slice_3": c})
            return project("joint_pred", result.transpose(0, 2, 1)), h, c

        # Reuse the predictor output across blank frames. Only emitted symbols advance state.
        zero = np.zeros((2, 1, 640), dtype=np.float32)
        prediction, h, c = predict(256, zero, zero)
        tokens = []
        for frame in project("joint_enc", encoded.transpose(0, 2, 1))[0]:
            for _ in range(10):
                hidden = project("joint_pre_net", frame+prediction)
                token = int(project("joint_post_net_hi", hidden).argmax())
                if token == 256:
                    break
                tokens.append(token)
                prediction, h, c = predict(token, h, c)
        return tokens
