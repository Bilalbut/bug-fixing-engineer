# Words and interview questions

Simple words, to say aloud. Every number here comes from this project.

## Word list

| Word | In simple words |
|---|---|
| Agent | A model in a loop. It picks an action, our code does it, and the model sees the result. |
| Context window | All the text the model can see at one time. |
| Token | A small piece of text, often a part of a word. |
| KV cache | Saved work for text the model has already read. It only helps when the start of the text is the same. |
| Compaction | Swapping a long history for a short summary. |
| Embedding | A list of numbers for the meaning of a text. |
| BM25 | Word search. Rare words that match give more points. |
| Rank fusion | Merging two result lists by place. High in both lists wins. |
| HNSW | A map with layers that finds near vectors without comparing all of them. |
| RoPE | It turns the numbers of a word by its place, like hands of a clock. So the model can see distance. |
| YaRN | A way to stretch RoPE for texts longer than the training. |
| Quantization | Storing the numbers of a model with fewer bits. |
| Temperature | How often the model picks a word that is not its first choice. |
| Sandbox | A locked box for code that we do not trust. |
| Prompt injection | Text in a file that tries to give orders to the model. |
| Hidden tests | Tests that the agent never sees. They catch false fixes. |

## Questions

**1. What did you build?**
An agent that fixes bugs in small Python projects. It runs on my own PC with a 9B model. It
reads code, makes an edit, runs the tests in a locked container and tries again. A judge with
hidden tests decides if the bug is really fixed.

**2. What was the main result?**
One try fixed 6 of 20 bugs. A simple loop fixed 16 of 20. My full system, with search, notes,
undo and best of three, also fixed 16. So more than one turn helped a lot, and my extra parts
showed no gain on these bugs.

**3. Why did the loop win?**
I looked at the 10 bugs it won. In 4 it learned from a failed test. In 3 it first read a file.
In 1 its first edit did not fit, and the second did. In 2 the first answer was already right.
The loop also had more calls and more tokens, so part of the gain is simply more tries.

**4. Why did the extra parts not help?**
They rarely had work to do. Best of three ran in 4 of 20 runs and gave the winning edit once.
The projects are small, so the first message often shows the right file already. I cannot say
that the parts are useless. I would test them on bigger projects.

**5. How do you know that this is not luck?**
For the loop against one try, all 10 bugs with a different result went to the loop. If both were
equally good, a split like that would come up about 2 times in 1,000. For the full system
against the loop it was 1 to 1, and that tells me nothing. It also does not prove that they are equal.

**6. How did you use the KV cache?**
I only add text at the end, so the start stays the same and the model does not read it again. In
my test, reading took 1,934 ms the first time and 179 ms with one turn added. There was a price:
the server kept old conversations in memory until it was full. I had to load the model again between runs.

**7. Why did you not use HNSW in the agent?**
My projects have a few dozen functions, so comparing with all of them is fast and exact. I wrote
HNSW myself to understand it. On 2,000 functions it found 99.3% of the true neighbours with 285
comparisons instead of 2,000.

**8. What would you do differently?**
I would use more and bigger bugs, and run each one several times. I would keep the scored bugs out
of the search test. I would test searching by meaning only: it found 16 of 25, both together 14.
That gap is too small to be sure. And I would change my rule for repeated reads: 10 of 17 failed runs got stuck.

**9. Can your agent cheat?**
In the 100 runs it did not. But I attacked my own judge, and four tricks fooled it, for example
code that replaces the function that runs the tests. The reason is that the changed code and the
tests share one Python process. I would move the test report out of that process.
