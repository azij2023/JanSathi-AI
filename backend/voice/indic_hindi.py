"""Single-utterance, CPU inference for the pinned 17-layer AI4Bharat Hindi checkpoint.

The installer reads the vocabulary and tensors from the NeMo archive. This adapter
implements just the frozen architecture, without importing the training toolkit.
"""
import json
import math

import torch
import torch.nn.functional as F


class HindiEncoder:
    def __init__(self, root):
        self.weights = torch.load(root / "hindi.ckpt", map_location="cpu", weights_only=True, mmap=True)
        self.vocab = json.loads((root / "hi.json").read_text(encoding="utf8"))
        self.predictor = torch.nn.LSTM(640, 640).eval()
        prefix = "decoder.prediction.dec_rnn.lstm."
        self.predictor.load_state_dict({k[len(prefix):]: v for k, v in self.weights.items() if k.startswith(prefix)})
        # Hindi occupies the seventh 256-piece slice in this revision's aggregate tokenizer.
        self.offset = 6 * 256
        self.ids = list(range(self.offset, self.offset + 256)) + [5632]

    def params(self, key):
        return self.weights[key+".weight"], self.weights.get(key+".bias")

    def features(self, wav):
        samples = wav - 0.97 * F.pad(wav[:, :-1], (1, 0))
        spec = torch.stft(samples, 512, 160, 400, self.weights["preprocessor.featurizer.window"],
                          return_complex=True)
        mel = self.weights["preprocessor.featurizer.fb"] @ spec.abs().square()
        log = (mel + 2**-24).log()
        return (log - log.mean(-1, keepdim=True)) / (log.std(-1, keepdim=True) + 1e-5)

    def attention(self, x, pos, prefix):
        length = len(x)
        def heads(inputs, key):
            return F.linear(inputs, *self.params(prefix+"linear_"+key)).view(-1, 8, 64).transpose(0, 1)

        q, k, v = (heads(x, key) for key in "qkv")
        content = (q + self.weights[prefix+"pos_bias_u"][:, None]) @ k.transpose(1, 2)
        relative = (q + self.weights[prefix+"pos_bias_v"][:, None]) @ heads(pos, "pos").transpose(1, 2)
        # Align the 2T-1 relative positions to the key index of each query.
        shifted = F.pad(relative, (1, 0)).view(8, 2*length, length)[:, 1:]
        shifted = shifted.reshape_as(relative)[:, :, :length]
        values = ((content + shifted) / 8).softmax(-1) @ v
        return F.linear(values.transpose(0, 1).reshape(length, 512), *self.params(prefix+"linear_out"))

    def block(self, x, pos, prefix):
        def norm(inputs, key):
            return F.layer_norm(inputs, (512,), *self.params(prefix+"norm_"+key))

        def feed(inputs, key):
            hidden = F.linear(norm(inputs, key), *self.params(prefix+key+".linear1"))
            return inputs + 0.5 * F.linear(F.silu(hidden), *self.params(prefix+key+".linear2"))

        x = feed(x, "feed_forward1")
        x = x + self.attention(norm(x, "self_att"), pos, prefix+"self_attn.")
        conv = prefix+"conv."
        h = norm(x, "conv").T.unsqueeze(0)
        h = F.glu(F.conv1d(h, *self.params(conv+"pointwise_conv1")), dim=1)
        h = F.conv1d(h, *self.params(conv+"depthwise_conv"), padding=15, groups=512)
        bn = conv+"batch_norm"
        h = F.batch_norm(h, self.weights[bn+".running_mean"], self.weights[bn+".running_var"], *self.params(bn))
        x = x + F.conv1d(F.silu(h), *self.params(conv+"pointwise_conv2"))[0].T
        return norm(feed(x, "feed_forward2"), "out")

    def encode(self, wav):
        x = self.features(wav).transpose(1, 2).unsqueeze(1)
        for layer in ("0", "2"):
            x = F.relu(F.conv2d(x, *self.params("encoder.pre_encode.conv."+layer), stride=2, padding=1))
        x = x.transpose(1, 2).flatten(2)[0]
        x = F.linear(x, *self.params("encoder.pre_encode.out")) * math.sqrt(512)
        steps = torch.arange(len(x)-1, -len(x), -1)[:, None]
        angles = steps * torch.exp(torch.arange(0, 512, 2) * (-math.log(10000) / 512))
        pos = torch.stack((angles.sin(), angles.cos()), -1).flatten(1)
        for layer in range(17):
            x = self.block(x, pos, f"encoder.layers.{layer}.")
        return x

    def ctc(self, encoded):
        weight, bias = self.params("ctc_decoder.decoder_layers.0")
        return F.linear(encoded, weight[self.ids, :, 0], bias[self.ids]).argmax(-1).tolist()

    def rnnt(self, encoded):
        def predict(token, state):
            embed = self.weights["decoder.prediction.embed.weight"][token]
            value, state = self.predictor(embed.view(1, 1, -1), state)
            return F.linear(value[0, 0], *self.params("joint.pred")), state

        prediction, state = predict(5632, None)
        tokens = []
        for frame in F.linear(encoded, *self.params("joint.enc")):
            for _ in range(10):
                scores = F.linear(F.relu(frame+prediction), *self.params("joint.joint_net.2.hi"))
                token = int(scores.argmax())
                if token == 256:
                    break
                tokens.append(token)
                # The per-language joint head feeds local IDs back to the predictor.
                prediction, state = predict(token, state)
        return tokens
