# Source inventory

The December 23, 2026 update covers the local working tree based on `c76c90bb503fda49a1244bae41f1bad9af58a797`. The table identifies the exact application files used for the technical references, including local changes. It excludes profiles, messages, credentials, installed packages and documentation.

## Release dependencies

- [`app.py`](../app.py#L8-L11) imports [`channels.py`](../channels.py) for all input modes. Telegram is optional. The channel module also handles ordinary keyboard and microphone replies.
- [`agent.py`](../agent.py#L12-L26) uses [`hardware.py`](../hardware.py) for settings, the profile path and context calibration defaults.
- [Setup](../setup#L39-L50) loads the memory checker. The [task tool builder](../agent.py#L695-L705) loads the writer’s long-request detector.

The [Git ignore rules](../.gitignore) allow application files by name. An allowed file may still be absent from a commit. Check that a release includes the modules above and the [audio dependency range](../requirements.txt#L1-L6). Contact mappings and receiver offsets live in the local profile.

## Application files

| File | SHA-256 |
|---|---|
| [actions.py](../actions.py) | `caf7efa4fed8839a5985b939ed7afff413b56d1a54b92b2af52eba1a14a4ae1a` |
| [agent.py](../agent.py) | `09de32337356838152539a37facba071194f6bbe5f77f61a5f04a4c0a1cb185e` |
| [app.py](../app.py) | `b10a90db5a2b4e762dd78b6e7c499d243974c182be5515037443f8f082e600c0` |
| [browser.py](../browser.py) | `bef5b5899dccfbf7a40b3120f865b0e304ee698b3ec0a0e5a4c6240cc8fee699` |
| [channels.py](../channels.py) | `d4eb6f96b6fe346a7897a567a7ddd3447ca24be4acf55bdab539645c6244e46e` |
| [context_window.py](../context_window.py) | `a235a61fb9a20aba14da54862d01920b83b5822ade1119cc10136edeb9e5f781` |
| [desktop.py](../desktop.py) | `8cd92cdda6fa7ba3ab88ad3118282573b82fc20176fa3ee09ffac004e2478b9b` |
| [documents.py](../documents.py) | `09349f57299cdca89c2c5e55ada26ada903d8f0a50706278909a83b62ec2315e` |
| [downloads.py](../downloads.py) | `30a77641ae9ba2bb858c5c47786a0a6c76150a18f48a65101ed92a30f943d80c` |
| [firefox_player.py](../firefox_player.py) | `bfaef317c12f144d3770afc30dff84d0eaec4d3609910dd5f8c22720ccfc9fe2` |
| [hardware.py](../hardware.py) | `b1f2e6c779feead2d47db79dcd333706d894c57dbd51a01a5c93681fa60dc28c` |
| [identity.py](../identity.py) | `ec948cd72a9b63f23f8a434a911c44af5d3eb748bc32a81db1eb4b51d752541a` |
| [launcher.py](../launcher.py) | `a4e0ae3c195bb6ff4b43378022bda3008b0241fd58e09f8a52a4fde7fc9738fd` |
| [maintenance.py](../maintenance.py) | `e5e72d0f85fc1166a92f441c3b9dcd80031a8d5b3e253601d69fdc6d9cfbf289` |
| [memory.py](../memory.py) | `2076af8ee32d19304fa9ea7e73b80d2c5ddf689b324107b3d9928955875e1001` |
| [persona.py](../persona.py) | `2a90129dac33ea7cf5579533981c2e23907ad4b97535cf276b8fa1ff6a73a66b` |
| [reader.py](../reader.py) | `a5e47e2dd45c51b2d6cb4f754d53989e48196922a7cd4d4d940de3e2eaca4b21` |
| [services.py](../services.py) | `3189b02f106f5a38a797ebcc4c1a4481ce87a2ebdc044f1993583a65f6b22442` |
| [skills.py](../skills.py) | `d098f7b0a5cb4d292ef0e21352cd9938416a2e4d9a9884b0d44fae7d81f276f7` |
| [voice.py](../voice.py) | `78bf57e7acfd8b0fcfa51790158e7d5d89975059a46f4a5e88db228ebdb67c95` |
| [writer.py](../writer.py) | `c9a2de5a7fe308f83b6fe8b974ec653ce20613df777d2ef285a8a7e0b0523008` |
| [inhabyt](../inhabyt) | `5ef35f720533335c55a9ad13f8ce244cc8a962a6d49b56891e5515d53b768e34` |
| [setup](../setup) | `14ec28056e9275f6044c5259bff8e8471481275d85a0861274520a4d6d2803c9` |
| [inhabyt.css](../inhabyt.css) | `347c74b4b9a87accb0004601a225610a52b75c8e1a0e5eccc87acc6f949b9321` |
| [inhabyt.svg](../inhabyt.svg) | `38150cd67639e41737ac428f941863de157e1185e76e899c8b97a682955f2756` |
| [requirements.txt](../requirements.txt) | `9b40c8b3a0651a166a076a34a018246bee02d904c0a33e88a34a8ec4c934294e` |

Source links follow the checkout. Compare a file’s digest with this table before relying on a line number from a different version. The [channel test](02-interface-voice.md#observed-channel-switches) and [recall results](memory-results.md) describe separate runs.

[Return to the documentation index](README.md)
