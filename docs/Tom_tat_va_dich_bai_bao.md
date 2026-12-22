# Tóm tắt & dịch bài báo — DT097

> **Bài báo:** Junli Jiang (Institute of Logic and Intelligence, Southwest University, Trung Quốc) &
> Pavel Naumov (School of Electronics and Computer Science, University of Southampton, Anh),
> *De re/de dicto distinction: a logicians' perspective on data anonymity*,
> **Journal of Cybersecurity**, 2025, tyae025 (Vol. 11, Issue 1). DOI: [10.1093/cybsec/tyae025](https://doi.org/10.1093/cybsec/tyae025)
> Nhận 16/12/2023 · sửa 30/07/2024 · chấp nhận 31/10/2024. Open Access, giấy phép **CC BY 4.0**.
> Bản gốc: [`docs/tyae025.pdf`](tyae025.pdf) (19 trang).

**Phạm vi tài liệu**

| Phần bài báo | Trong tài liệu này |
|---|---|
| Abstract, Keywords | Dịch đầy đủ (§1) |
| Introduction | Dịch đầy đủ (§2) |
| Preliminaries | Dịch tóm lược (§3) |
| De re/de dicto data-informed knowledge; Overt knowledge & traceability (3 ví dụ khảo sát) | Dịch đầy đủ ý, giữ nguyên công thức (§4) |
| Syntax and semantics — Definition 1, 2 | Dịch đầy đủ (§5) |
| Undefinability results | Tóm tắt phát biểu định lý + ý tưởng chứng minh (§6) |
| Axioms | Dịch đầy đủ danh sách tiên đề + giải thích của tác giả (§7) |
| Soundness, Completeness | Tóm tắt (§8) — phần chứng minh kỹ thuật không dịch |
| Future work: k-anonymity | Dịch đầy đủ (§9) |
| Conclusion | Dịch đầy đủ (§10) |
| §11–13 (liên hệ DT097, hạn chế) | **Diễn giải của người thực hiện**, không phải nội dung bài báo |

Ký hiệu: bài báo dùng `w, a ⊩ φ` ("tại thế giới w, với tác nhân a, φ đúng"); `⊮` là phủ định.

---

## 1. Abstract — Tóm tắt

> The distinction between de re (of the thing) and de dicto (of what is said) readings of sentences has long been the topic of studies in logic and philosophy of language. The article proposes to apply these concepts to anonymity. It argues that, in the proposed setting, de dicto knowledge preserves anonymity, while de re knowledge does not. The article also considers a third, "overt," form of knowledge. The main technical result is a sound and complete logical system that captures the interplay between a data traceability expression and the de re, de dicto, and overt knowledge modalities. The article also shows that the three knowledge modalities are not definable through each other even in the presence of the traceability expression.

**Bản dịch:** Sự phân biệt giữa cách hiểu *de re* (về bản thân sự vật) và *de dicto* (về điều được nói ra) của các câu từ lâu đã là chủ đề nghiên cứu của logic học và triết học ngôn ngữ. Bài báo đề xuất áp dụng các khái niệm này vào **tính ẩn danh**. Bài báo lập luận rằng, trong bối cảnh được đề xuất, **tri thức de dicto bảo toàn tính ẩn danh, còn tri thức de re thì không**. Bài báo cũng xem xét một dạng tri thức thứ ba là tri thức **"công khai" (overt)**. Kết quả kỹ thuật chính là một **hệ logic đúng đắn và đầy đủ** (sound and complete), mô tả tương tác giữa biểu thức **truy vết dữ liệu** (data traceability) và ba toán tử tri thức de re, de dicto, overt. Bài báo cũng chỉ ra rằng ba toán tử tri thức này **không thể định nghĩa qua nhau**, kể cả khi có thêm biểu thức truy vết.

**Từ khóa:** de re; de dicto; ẩn danh dữ liệu (data anonymity); tiên đề hóa (axiomatization); tính đầy đủ (completeness); tính không định nghĩa được (undefinability).

---

## 2. Introduction — Giới thiệu

**Đoạn 1.** Hãy tưởng tượng bạn có một người hàng xóm tử tế mà bạn rất quý với tư cách một con người. Đồng thời, bạn lại ghét người giàu. Người hàng xóm của bạn giàu, nhưng bạn không biết điều đó. Như vậy, bạn vừa quý vừa ghét người hàng xóm cùng một lúc. Tuy nhiên, hai cảm xúc này mang hai nghĩa khác nhau. Bạn quý anh ấy với tư cách *một cá nhân*, nhưng bạn ghét *danh xưng* ("người giàu") áp dụng cho anh ấy. Trong triết học ngôn ngữ, sự khác biệt này thường được gọi là phân biệt de re/de dicto [1–6]. Bạn quý người hàng xóm theo nghĩa **de re** (về sự vật) và ghét anh ấy theo nghĩa **de dicto** (về điều được nói). Phân biệt de re/de dicto là một thuật ngữ bao trùm, được các học giả hiểu theo nhiều cách khác nhau, và không chỉ áp dụng cho sở thích. Một ví dụ khác: bạn đang đi tàu và một hành khách bắt đầu đưa ra lời khuyên y tế gây bất ngờ. Nhiều khả năng bạn sẽ không tin người lạ đó theo nghĩa de re. Tuy nhiên, bạn có thể là người tin tưởng mọi bác sĩ. Nếu hành khách đó, mà bạn không hề biết, tình cờ là bác sĩ, thì bạn tin cô ấy theo nghĩa de dicto dù không tin theo nghĩa de re.

**Đoạn 2.** Ngoài các ví dụ về sở thích và niềm tin, phân biệt de re/de dicto còn thể hiện trong **tri thức**. Hãy tưởng tượng một cô gái trẻ tên Ann đang đi dạo trong công viên. Ann được cho làm con nuôi từ khi còn nhỏ và chưa bao giờ gặp mẹ ruột. Ann tò mò mẹ mình là ai nên đã nhờ một người bạn thân đi tìm. Khi đi dạo, Ann thấy một bà cụ ngồi trên ghế đá. Cả hai đều không biết rằng bà cụ chính là mẹ của Ann. Xét hai kịch bản có thể xảy ra tiếp theo. *Kịch bản thứ nhất:* bà cụ nói với Ann rằng bà đang bị ốm. Khi đó Ann biết bà cụ bị ốm, mà bà cụ là mẹ Ann, nên Ann biết **de re** rằng mẹ mình bị ốm. *Kịch bản thứ hai:* trong lúc đang nói chuyện thời tiết với bà cụ, Ann nhận được tin nhắn của bạn: người bạn đã tìm ra mẹ Ann và biết rằng bà đang bị ốm. Khi đó Ann biết **de dicto** rằng mẹ mình bị ốm. Hai dạng tri thức này rất khác nhau. Ở kịch bản thứ nhất, Ann có thể nói với bà cụ rằng cô rất tiếc khi bà bị ốm, có thể giới thiệu một bác sĩ. Còn ở kịch bản thứ hai, việc Ann giới thiệu bác sĩ cho bà cụ sẽ rất kỳ lạ.

**Đoạn 3.** Ví dụ cuối cùng: giả sử Ann là hàng xóm của bạn và bạn làm kỹ thuật viên tại một phòng khám. Ann đến phòng khám, y tá lấy mẫu máu của Ann và gửi cho bạn kèm chỉ định của bác sĩ: xét nghiệm xem "bệnh nhân" có mang thai không. Bạn làm xét nghiệm và biết rằng bệnh nhân quả thật đang mang thai. Bệnh nhân đó là Ann, hàng xóm của bạn, nhưng bạn không biết điều này. Dù vậy, giờ đây bạn biết **de dicto** rằng Ann mang thai. Vì bạn biết điều này theo nghĩa de dicto, tri thức của bạn thực chất là về **danh xưng "bệnh nhân"**, chứ không phải về Ann với tư cách một con người. Chừng nào tri thức này còn là de dicto, nó **không vi phạm tính ẩn danh** của Ann. Tuy nhiên, nếu bạn có thể **truy vết** mẫu máu tới người hàng xóm Ann, bạn sẽ biết **de re** rằng cô ấy mang thai. Tri thức này sẽ **phá vỡ tính ẩn danh** của Ann và xâm phạm quyền riêng tư của cô. Như ví dụ cho thấy, khi áp dụng vào tri thức dựa trên dữ liệu (như kết quả xét nghiệm), phân biệt de re/de dicto cho ta một cách để **đặc trưng hóa tính ẩn danh**. Dĩ nhiên, quyền riêng tư/ẩn danh là khái niệm rộng, các khía cạnh khác nhau có thể được nắm bắt bằng các cách tiếp cận hình thức khác nhau. Chúng tôi không cho rằng phân biệt de re/de dicto có thể thay thế các cách định nghĩa ẩn danh đã có, nhưng cho rằng nó có thể **bổ sung** cho chúng một cách có ý nghĩa.

**Đoạn 4.** Trong bài báo này, chúng tôi đề xuất một hệ logic hình thức mô tả tương tác giữa tri thức dựa trên dữ liệu dạng **de re (không ẩn danh)** và dạng **de dicto (đã ẩn danh)**. Ngoài các toán tử biểu diễn hai dạng tri thức đó, hệ còn có **biểu thức truy vết dữ liệu** và toán tử tri thức thứ ba là **overt**. Để định nghĩa ngữ nghĩa hình thức của hệ logic, chúng tôi kết hợp hai hướng nghiên cứu vốn độc lập: **logic egocentric hai chiều** và **logic nhận thức dựa trên dữ liệu** (data-informed epistemic logic). Kết quả kỹ thuật chính là: các toán tử đề xuất **không định nghĩa được qua nhau**, và một **định lý đầy đủ** cho hệ logic mô tả tương tác giữa chúng.

**Đoạn 5.** Phần còn lại của bài báo được tổ chức như sau. Trước hết, chúng tôi thảo luận về logic egocentric và tri thức dựa trên dữ liệu. Sau đó, chúng tôi đưa ra thêm vài ví dụ hình thức minh họa sự khác biệt giữa tri thức de re, de dicto và overt. Mục "Syntax and semantics" giới thiệu ngôn ngữ của hệ và ngữ nghĩa hình thức. Mục "Undefinability results" chỉ ra rằng các toán tử biểu diễn ba dạng tri thức này không định nghĩa được qua nhau. Mục "Axioms" phát biểu các tiên đề và luật suy diễn; hai mục tiếp theo chứng minh tính đúng đắn và đầy đủ. Mục "Future work" thảo luận về **k-anonymity** và cách nó có thể được biểu diễn trong khung lý thuyết của chúng tôi.

---

## 3. Preliminaries — Kiến thức nền (dịch tóm lược)

**Logic egocentric.** Theo truyền thống, ngữ nghĩa logic modal được định nghĩa qua quan hệ thỏa mãn `w ⊩ φ` giữa một thế giới khả dĩ và một công thức, tức φ mô tả một tính chất của *thế giới*. Prior đề xuất logic **egocentric**, mô tả tính chất của *tác nhân*: `a ⊩ "đang mang thai"`. Seligman, Liu và Girard đưa vào toán tử bạn bè F ("mọi người bạn của a…"); các tác giả trước đó có toán tử L ("thích những người mà…"). Độc lập với hướng này, triết học ngôn ngữ phát triển **ngữ nghĩa hai chiều**: giá trị chân lý phụ thuộc vào thế giới hiện tại *và* một tham số khác (indexical), được Stalnaker hình dung như các ô của một ma trận. Grove và Halpern kết hợp hai ý tưởng, dùng **tác nhân** làm indexical, cho quan hệ ba ngôi `w, a ⊩ φ` ("a đang mang thai ở thế giới w, nhưng có thể không ở thế giới khác"). Bài báo gọi đây là ngữ nghĩa egocentric (hai chiều), và phát triển tiếp kỹ thuật ma trận Stalnaker bằng cách đặt **cấu trúc cây** trên các ô ma trận.

**Tri thức dựa trên dữ liệu (data-informed knowledge).** Giả sử có một đồng hồ số trên tường, ký hiệu `t` là giờ hiển thị. Nếu ở thế giới `w` đồng hồ chỉ 13:24 thì *bất kỳ ai* nhìn đồng hồ đều kết luận được "bây giờ là buổi chiều". Tri thức này **được cung cấp bởi biến dữ liệu t**: `w ⊩ K_t "Bây giờ là buổi chiều"`. Bài báo nghiên cứu dạng tri thức này trong bối cảnh egocentric hai chiều.

---

## 4. Ba ví dụ khảo sát — trái tim trực giác của bài báo

### 4.1 Hình 1 — de dicto đúng, de re sai

Một khảo sát Kế hoạch hóa gia đình giả định chỉ hỏi 3 câu: **tuổi, giới tính, có đang mong con không**. Chỉ có 4 người tham gia: a, b, c, d. Ai cũng biết d 25 tuổi, những người còn lại 23 tuổi; a và c là nữ, b và d là nam; (a, b) và (c, d) là hai cặp vợ chồng. Giả sử chỉ phụ nữ có thể mang thai, nên có **4 thế giới khả dĩ** w₁…w₄ (Hình 1). Thế giới thực là **w₁: chỉ a đang mong con**.

Nếu ai đó chỉ thấy bản ghi ẩn danh của a là `(23, F, +)`, người đó biết "người trả lời" đang mang thai, và vì người trả lời chính là a nên có thể nói dữ liệu của a cung cấp tri thức rằng a mang thai:

`w₁, a ⊩ K_{age,sex,reply} "is pregnant"`  (1)

Nhưng người quan sát dữ liệu `(23, F, +)` **không phân biệt được** dữ liệu của a ở w₁ với dữ liệu của **c ở w₂**, nên cũng có thể nói dữ liệu của a *không* cung cấp tri thức rằng a mang thai:

`w₁, a ⊮ K_{age,sex,reply} "is pregnant"`  (2)

Mâu thuẫn giữa (1) và (2) đến từ việc chúng nói về **hai loại tri thức khác nhau**. Ở (1), K là tri thức về **cái tên "người tham gia"**, mà ở thế giới hiện tại tình cờ chỉ a. Ở (2), K là tri thức về **chính người tham gia thực**. Bài báo thay K bằng hai toán tử **D** (de dicto) và **R** (de re):

`w₁, a ⊩ D_{age,sex,reply} "is pregnant"`  `w₁, a ⊮ R_{age,sex,reply} "is pregnant"`

> Vì tri thức de re về φ tiết lộ φ đúng với **người thật**, nó **không bảo toàn ẩn danh** và có thể vi phạm quyền riêng tư. Ngược lại, nếu dữ liệu cá nhân chỉ cung cấp tri thức de dicto thì nó tiết lộ φ về "người tham gia", không phải một người thật, nên nhìn chung **bảo toàn ẩn danh**.

### 4.2 Hình 2 — de re đúng, de dicto sai (kết quả phản trực giác)

Người đọc có thể nghĩ de re mạnh hơn de dicto, tức biết de re thì cũng biết de dicto. **Điều này sai.** Sửa khảo sát: thay câu hỏi giới tính bằng **thành phố đang sống** (a, b sống ở Bath; c, d sống ở York, thông tin công khai), và thay câu hỏi thành **"Gia đình bạn có đang mong con không?"**. Thế giới thực vẫn là w₁, chỉ a mang thai.

- Bản ghi của a là `(23, Bath, +)`, **trùng với bản ghi của chồng là b** trong cùng thế giới w₁, mà b không mang thai. Vì vậy không thể kết luận "người tham gia" mang thai:
  `w₁, a ⊮ D_{age,city,reply} "is pregnant"`  (3)
- Nhưng ở **mọi** thế giới, hễ có ai có dữ liệu `(23, Bath, +)` thì **a mang thai** ở thế giới đó. Vì vậy bất kỳ người quan sát nào cũng biết de re rằng a mang thai:
  `w₁, a ⊩ R_{age,city,reply} "is pregnant"`  (4)

### 4.3 Hình 3 — tri thức overt và khả năng truy vết

Hai dạng tri thức trên được cung cấp bởi dữ liệu **đã ẩn danh**, và không dạng nào mạnh hơn dạng nào. Dạng thứ ba là tri thức từ **dữ liệu không ẩn danh**: được cho cả dữ liệu *lẫn* việc dữ liệu đó thuộc về ai. Bài báo gọi đây là **tri thức overt**, ký hiệu **O**.

Hình 3 chỉ khác Hình 2 ở chỗ **c chuyển đến Bath** (vẫn là vợ của d, d vẫn ở York). Khi đó:
- `w₁, a ⊮ D_{age,city,reply} "is pregnant"`  (5): lý do giống (3).
- `w₁, a ⊮ R_{age,city,reply} "is pregnant"`  (6): dữ liệu của a ở w₁ trùng dữ liệu của c ở w₂, mà ở w₂ a không mang thai. Việc c chuyển nhà làm (4) trở thành sai.
- `w₁, a ⊩ O_{age,city,reply} "is pregnant"`  (7): ai biết dữ liệu `(23, Bath, +)` **và được cho biết dữ liệu là của a** thì biết a mang thai, vì ở mọi thế giới mà dữ liệu của a là `(23, Bath, +)`, a đều mang thai.

**Khả năng truy vết (traceability).** Tập biến dữ liệu X là *truy vết được* tới a ở thế giới w nếu biết giá trị các biến này của a thì biết được dữ liệu là của ai, ký hiệu `w, a ⊩ !X`. Ở Hình 1, `w₁, b ⊩ !{age,sex,reply}`, vì chỉ có **một** người 23 tuổi là nam. Ngược lại `w₁, a ⊮ !{age,sex,reply}`, vì dữ liệu `(23, F, +)` có thể đến từ a ở w₁ hoặc từ c ở w₂.

---

## 5. Syntax and semantics — Cú pháp và ngữ nghĩa

Cố định một tập biến dữ liệu V (ví dụ age, sex, city, reply) và một tập mệnh đề nguyên tử (ví dụ "is pregnant", "lives in Bath"). Một **dataset** là một tập con bất kỳ của V. Ngữ nghĩa không quan tâm giá trị cụ thể của biến, chỉ quan tâm hai cặp (thế giới, tác nhân) có **cùng hay khác** giá trị, nên mỗi biến được xem như một **quan hệ tương đương**.

**Definition 1 (Mô hình).** Một mô hình là bộ `(W, A, {∼ₓ}ₓ∈V, π)`, trong đó:
1. W là tập (có thể rỗng) các **thế giới**;
2. A là tập (có thể rỗng) các **tác nhân**;
3. `∼ₓ` là một **quan hệ tương đương trên W × A** với mỗi biến dữ liệu x ∈ V;
4. `π(p) ⊆ W × A` với mỗi mệnh đề nguyên tử p.

Viết `(u₁,a₁) ∼_X (u₂,a₂)` nếu `(u₁,a₁) ∼ₓ (u₂,a₂)` với mọi x ∈ X. Đặc biệt, `(u₁,a₁) ∼_∅ (u₂,a₂)` luôn đúng. Khác logic modal truyền thống, π(p) là tập các **cặp**: `(u, a) ∈ π("is pregnant")` nghĩa là a mang thai ở thế giới u.

**Ngôn ngữ Φ:** `φ ::= p | !X | ¬φ | φ ∨ φ | O_X φ | D_X φ | R_X φ`. Đọc là: `!X` "dataset X truy vết được"; `O_X φ` "X cung cấp tri thức overt về φ"; `D_X φ` "X cung cấp tri thức de dicto về φ"; `R_X φ` "X cung cấp tri thức de re về φ".

**Definition 2 (Quan hệ thỏa mãn).** Với mô hình, thế giới w ∈ W, tác nhân a ∈ A và công thức φ:
1. `w, a ⊩ p` nếu `(w, a) ∈ π(p)`;
2. `w, a ⊩ !X` nếu **a = b** với mọi thế giới u và mọi tác nhân b sao cho `(w,a) ∼_X (u,b)`;
3. `w, a ⊩ ¬φ` nếu `w, a ⊮ φ`;
4. `w, a ⊩ φ ∨ ψ` nếu `w, a ⊩ φ` hoặc `w, a ⊩ ψ`;
5. `w, a ⊩ O_X φ` nếu `u, a ⊩ φ` với mọi thế giới u sao cho `(w,a) ∼_X (u,a)`;
6. `w, a ⊩ D_X φ` nếu `u, b ⊩ φ` với mọi thế giới u và **mọi tác nhân b** sao cho `(w,a) ∼_X (u,b)`;
7. `w, a ⊩ R_X φ` nếu `u, a ⊩ φ` với mọi thế giới u và mọi tác nhân b sao cho `(w,a) ∼_X (u,b)`.

Giải thích của tác giả: mục 2 nói rằng ở thế giới w, dataset X về a **xác định duy nhất** a. Mục 5 giả định **danh tính của a được tiết lộ**, nên chỉ xét các thế giới u mà dữ liệu X *của chính a* trùng với ở w. Mục 6 và 7 **không** giả định danh tính được tiết lộ, nên xét mọi cặp (u, b) có dữ liệu X trùng với (w, a). Khác nhau ở chỗ: D kết luận về **người b có dữ liệu đó**, R kết luận về **chính a**.

---

## 6. Undefinability results — Kết quả không định nghĩa được (tóm tắt)

Dùng kỹ thuật **"đại số tập chân lý"** (truth sets algebra), chỉ cần **một** mô hình thay vì phương pháp bisimulation truyền thống. Tập chân lý `⟦φ⟧ = {(w,a) | w,a ⊩ φ}`; hai công thức tương đương ngữ nghĩa nếu có cùng tập chân lý trong mọi mô hình.

- **Định lý 1:** `R_x p` không tương đương với bất kỳ công thức nào **không chứa R**.
- **Định lý 2:** `O_x p` không tương đương với bất kỳ công thức nào **không chứa O**.
- **Định lý 3:** `D_x p` không tương đương với bất kỳ công thức nào **không chứa D**.

Ý tưởng chứng minh Định lý 1: xây mô hình 3 thế giới {w, u, v} × 2 tác nhân {a, b}, biến x chia 6 ô thành hai lớp tương đương. Chứng minh rằng mọi công thức không dùng R đều có tập chân lý thuộc {⟦p⟧, ⟦⊥⟧, ⟦¬p⟧, ⟦⊤⟧}, trong khi `R_x p` có tập chân lý khác. Định lý 2 và 3 chứng minh tương tự với các mô hình ở Hình 5 và 6.
⇒ Ba dạng tri thức là **ba khái niệm thực sự độc lập**.

---

## 7. Axioms — Hệ tiên đề

Ngoài các hằng đúng mệnh đề, hệ gồm các tiên đề (□ là một trong các toán tử được chỉ định):

1. **Truth:** `O_X φ → φ`
2. **Introspection of De Re Knowledge:** `R_X φ → O_X R_X φ`
3. **Negative Introspection:** `¬□_X φ → □_X ¬□_X φ`, với □ ∈ {O, D}
4. **Distributivity:** `□_X(φ → ψ) → (□_X φ → □_X ψ)`, với □ ∈ {O, D, R}
5. **Monotonicity:** `□_X φ → □_Y φ` và `!X → !Y`, với X ⊆ Y, □ ∈ {O, D, R}
6. **Overt Knowledge:** `□_X φ → O_X φ`, với □ ∈ {D, R}
7. **Introspection of Traceability:** `!X → D_X !X`
8. **Data-Free Knowledge:** `□_∅ φ → R_∅ φ`, với □ ∈ {O, D}
9. **Traceable Data:** `!X → (O_X φ → □_X φ)`, với □ ∈ {D, R}

**Luật suy diễn:** Necessitation `φ ⟹ D_X φ` và Modus Ponens `φ, φ → ψ ⟹ ψ`. Luật Necessitation cho O và R suy ra được trong hệ.

**Giải thích của tác giả (dịch):**
- Truth, Negative Introspection và Distributivity là các tiên đề chuẩn của logic nhận thức. Truth đúng với cả ba toán tử nhưng chỉ cần phát biểu cho O, vì với D và R nó suy ra được nhờ tiên đề Overt Knowledge.
- Negative Introspection **không** đúng tổng quát với R; positive introspection cũng không. Tuy nhiên một dạng yếu hơn đúng, chính là tiên đề Introspection of De Re Knowledge.
- **Introspection of Traceability:** nếu dữ liệu xác định duy nhất tác nhân thì dữ liệu cung cấp tri thức de dicto về điều đó.
- **Data-Free Knowledge** cùng với Overt Knowledge cho thấy `O_∅ φ` và `R_∅ φ` tương đương, nhưng `D_∅ φ` thì không: `D_∅ φ` đòi φ đúng với **mọi thế giới và mọi tác nhân**.
- **Traceable Data** cùng với Overt Knowledge cho thấy: **khi dữ liệu truy vết được thì ba dạng tri thức không còn khác nhau**, tức ẩn danh mất ý nghĩa.

## 8. Soundness & Completeness (tóm tắt)

- **Định lý 4 (Đúng đắn):** mọi định lý của hệ đều đúng tại mọi (w, a) của mọi mô hình.
- **Định lý 6 (Đầy đủ mạnh):** nếu φ không suy ra được từ tập giả thiết Γ thì tồn tại mô hình và một điểm mà mọi γ ∈ Γ đúng còn φ sai.
- Công cụ mới: **Cartesian tree**, là cấu trúc cây trên các ô của ma trận *thế giới × tác nhân*, với cạnh gán nhãn bằng dataset. Bản "loaded" gán thêm cho mỗi ô một tập phù hợp tối đại. **Định lý 5 (Mở rộng):** mọi Cartesian tree có tải hữu hạn đều mở rộng được thành một cây đầy đủ, từ đó dựng **mô hình chính tắc** (canonical model). Kỹ thuật này phát triển tiếp phương pháp ma trận của Naumov & Tao, kết hợp với Fagin–Halpern–Vardi.

---

## 9. Future work: k-anonymity (dịch đầy đủ)

Thuật ngữ "k-anonymity" thường chỉ bối cảnh mà một số thông tin về một tác nhân không những không dùng được để xác định chính xác tác nhân đó, mà thậm chí không dùng được để xác định một **nhóm k tác nhân** chứa tác nhân đó. Khái niệm này được nghiên cứu rộng rãi trong tài liệu cơ sở dữ liệu [32, 33], và cũng được các nhà logic học nghiên cứu trong bối cảnh tri thức [34] và hành động [35]. Trong bối cảnh bài báo, có ít nhất **hai khái niệm khác nhau** nắm bắt hai khía cạnh khác nhau của k-anonymity.

**(a) k-truy vết (k-traceability).** Tổng quát hóa biểu thức truy vết `!X` bằng cách sửa mục 2 của Definition 2:

> `w, a ⊩ !ₖX` khi có các tác nhân `a₁, …, aₖ ∈ A` sao cho với mọi thế giới u và mọi tác nhân b, nếu `(w,a) ∼_X (u,b)` thì `b ∈ {a₁, …, aₖ}`.

`!₁X` tương đương với `!X`. Tiên đề Monotonicity và Introspection of Traceability vẫn đúng với k-truy vết: `!ₖX → !ₖY` nếu X ⊆ Y; `!ₖX → D_X !ₖX`.

**(b) Tri thức de re "về một ai đó" `R^∃`.** Theo (4), ở w₁, biết age, city, reply của a cung cấp tri thức de re rằng a mang thai. Giả sử thay vì phiếu của a, ta xem phiếu của **chồng cô là b**. Hai phiếu điền giống hệt nhau (Hình 2), nhưng phiếu của b tất nhiên không cung cấp tri thức de re rằng *b* mang thai: `w₁, b ⊮ R_{age,city,reply} "is pregnant"`. Dù vậy, phiếu của anh ấy **có** cung cấp tri thức de re rằng **vợ anh ấy, a, mang thai**. Nói cách khác, dữ liệu trong phiếu của b không vi phạm quyền riêng tư của chính b, nhưng **vi phạm quyền riêng tư của vợ anh ấy**. Ngôn ngữ ban đầu không biểu diễn được điều này. Có thể thêm toán tử `R^∃` ("tri thức de re về một ai đó"):

> `w, a ⊩ R^∃_X φ` nếu có tác nhân a′ sao cho với mọi thế giới u và mọi tác nhân b, nếu `(w,a) ∼_X (u,b)` thì `u, a′ ⊩ φ`.

Trong ví dụ: `w₁, b ⊩ R^∃_{age,city,reply} "is pregnant"`. Các tính chất được kỳ vọng: `R_X φ → R^∃_X φ`; `R^∃_X φ → R^∃_Y φ` nếu X ⊆ Y. Tính chất bất ngờ là introspection `R^∃_X φ → D_X R^∃_X φ`, **mạnh hơn** tiên đề tương ứng của R vì nó đúng cho tri thức *de dicto*, không chỉ overt.

**(c) Toán tử `Rₖ`.** Xét một khảo sát hỏi tác nhân "có người con nào của bạn sắp kết hôn không". Tác nhân a có k người con đã trưởng thành và trả lời *có*. Nếu khảo sát đủ thông tin để truy vết danh tính a, thì dataset X cung cấp tri thức rằng **một trong k người con** sắp kết hôn, ký hiệu `Rₖ_X "is getting married"`. Tổng quát:

> `w, a ⊩ Rₖ_X φ` nếu có các tác nhân `a₁, …, aₖ` sao cho với mọi thế giới u và mọi tác nhân b, nếu `(w,a) ∼_X (u,b)` thì `u, aᵢ ⊩ φ` với một i ≤ k nào đó.

Mệnh đề `¬Rₖ_X φ` nghĩa là **dataset X không đủ thông tin để xác định một nhóm k tác nhân mà một trong số đó có tính chất φ**. Vì vậy, giống `¬!ₖX`, nó nắm bắt một khía cạnh của k-anonymity. Một số tính chất: `R₁_X φ ↔ R^∃_X φ`; `Rₖ_X φ → D_X Rₖ_X φ`; `Rₖ_X φ → Rₖ_Y φ` nếu X ⊆ Y; `Rₖ_X φ → R_ℓ_Y φ` nếu ℓ ≤ k.

**Tiên đề hóa đầy đủ cho tương tác giữa `!ₖX` và `Rₖ_X` vẫn là câu hỏi mở.**

---

## 10. Conclusion — Kết luận (dịch đầy đủ)

> In this article, we observed that what one "knows" about an agent based on the agent's data can be defined in three different ways. We called them de re, de dicto, and overt forms of knowledge. Out of these three forms, only de dicto knowledge preserves the privacy of the agent. Our main technical results are the mutual undefinability of these three forms of knowledge in an egocentric setting even when the traceability expression ! is used and a sound and complete logical system describing the interplay between the three forms of knowledge and the traceability expression. Finally, in the "Future work" section, we discuss how our approach can be generalized to capture two forms of k-anonymity.

**Bản dịch:** Trong bài báo này, chúng tôi nhận thấy điều mà một người "biết" về một tác nhân dựa trên dữ liệu của tác nhân đó có thể được định nghĩa theo ba cách khác nhau, gọi là tri thức **de re, de dicto và overt**. Trong ba dạng này, **chỉ tri thức de dicto bảo toàn quyền riêng tư** của tác nhân. Kết quả kỹ thuật chính là **tính không định nghĩa được lẫn nhau** của ba dạng tri thức trong bối cảnh egocentric, kể cả khi dùng biểu thức truy vết `!`, và một **hệ logic đúng đắn và đầy đủ** mô tả tương tác giữa ba dạng tri thức và biểu thức truy vết. Cuối cùng, ở mục "Future work", chúng tôi thảo luận cách tổng quát hóa phương pháp để nắm bắt **hai dạng k-anonymity**.

---

## 11. Liên hệ sang phần thực nghiệm DT097 *(diễn giải của người thực hiện)*

Bài báo là **lý thuyết logic thuần túy**: không có dataset, không có thuật toán ẩn danh, không có số liệu thực nghiệm. Phần "tái lập" của DT097 vì vậy là **hiện thực hóa các khái niệm của bài báo trên một bảng dữ liệu thật** (UCI Adult). Bảng dữ liệu tương ứng với **một thế giới duy nhất** (W = {w}), các record là các tác nhân, các QI là các biến dữ liệu.

| Khái niệm trong bài báo | Trong DT097 (một thế giới) |
|---|---|
| Biến dữ liệu, dataset X | QI: age, sex, education, marital_status, occupation, native_country |
| `(w,a) ∼_X (w,b)` | a, b có cùng giá trị QI (sau tổng quát hóa), tức **cùng equivalence class** |
| `!X` (truy vết được) | Equivalence class kích thước **1**: metric "Record duy nhất (%)", "Attack: định danh chắc chắn (%)" |
| `¬!ₖ₋₁X` với mọi record | **k-anonymity**: mỗi class có ≥ k người, nên không bao được bằng k−1 người |
| `D_X "income = v"` | Class **đồng nhất** về income (l = 1): "ai có tổ hợp QI này cũng có income = v" |
| `D_X` kết hợp kiến thức nền (biết nạn nhân có QI đó) | **Homogeneity attack**: lý do cần **l-diversity**; metric "Attack: biết chắc income (%)" |
| Tri thức *xác suất* (bài báo không mô hình hóa) | **t-closeness**: đo phân phối income của class lệch bao nhiêu so với toàn bảng |
| Tiên đề *Traceable Data* | Khi record là duy nhất, biết dữ liệu tức là biết người: before có **23%** nạn nhân bị định danh chắc chắn |
| *Monotonicity* (X ⊆ Y ⇒ biết nhiều hơn) | Attacker biết càng nhiều QI thì class càng nhỏ; **tổng quát hóa** làm giảm "độ phân giải" của X |

Thông điệp khi trình bày: **k-anonymity chỉ chặn truy vết** (`!X`, `!ₖX`). Một class k người đồng nhất về income vẫn cho attacker tri thức chắc chắn kiểu `D_X`, và khi attacker biết nạn nhân thuộc class đó thì tri thức trở thành tri thức về **chính cá nhân**. Đây là trực giác "ẩn danh danh tính chưa đủ, phải xét loại tri thức mà dữ liệu cho phép suy ra". Số liệu DT097 minh họa trực tiếp: với k=5, l=1, k-anonymity đạt nhưng vẫn còn class l = 1; thêm l=2 thì tỉ lệ "biết chắc income" về 0%.

## 12. Hạn chế / điểm cần lưu ý khi tái lập *(≥ 5 điểm, theo yêu cầu đề tài)*

1. **Không có dataset gốc** ("No mandatory dataset"). DT097 dùng UCI Adult thay thế, nên không có "kết quả của paper" để so số liệu.
2. **Không có thuật toán hay metric thực nghiệm** trong bài báo. Các metric k/l/t, information loss, re-identification risk lấy từ tài liệu ẩn danh hóa kinh điển (Sweeney 2002; Machanavajjhala et al. 2007; Li et al. 2007; Iyengar 2002).
3. Mô hình bài báo có **nhiều thế giới khả dĩ** (các khả năng dữ liệu theo hiểu biết của người quan sát); bảng thực nghiệm chỉ là **một thế giới**. Khi W chỉ có một phần tử, `R_X φ` suy biến thành "φ đúng với a" và `O_X φ` thành φ, nên chỉ `!X`, `!ₖX` và `D_X` có đối ứng thực nghiệm rõ ràng.
4. Bài báo mô hình hóa tri thức **chắc chắn** (đúng ở mọi khả năng), không có tri thức **xác suất** (ví dụ 99,7% người trong nhóm có income ≤ 50K). Khoảng trống này t-closeness bù đắp.
5. k-anonymity chỉ được **phác thảo** ở Future work (`!ₖX`, `Rₖ`). Tiên đề hóa đầy đủ là **câu hỏi mở**, nên không có định lý về k-anonymity để kiểm chứng bằng thực nghiệm.
6. Toán tử `R^∃` chỉ ra rủi ro **dữ liệu của người này làm lộ thông tin người khác** (người chồng làm lộ việc vợ mang thai). Các metric dựa trên equivalence class (k/l/t) **không đo** loại rủi ro này.
7. Kết quả thực nghiệm phụ thuộc **giả định về attacker** (biết đủ QI và biết hierarchy tổng quát hóa) và lựa chọn QI. Cần nêu rõ trong threat model.

## 13. Thuật ngữ

| Tiếng Anh | Tiếng Việt |
|---|---|
| de re / de dicto | về sự vật / về điều được nói (về danh xưng) |
| overt knowledge | tri thức công khai (biết cả dữ liệu lẫn chủ sở hữu) |
| (data) traceability, `!X` | khả năng truy vết dữ liệu |
| k-traceability, `!ₖX` | k-truy vết |
| data-informed knowledge | tri thức dựa trên dữ liệu |
| modality | toán tử tình thái |
| egocentric logic | logic egocentric (đánh giá trên cặp thế giới–tác nhân) |
| designator | danh xưng |
| truth set | tập chân lý |
| sound / complete | đúng đắn / đầy đủ |
| undefinability | tính không định nghĩa được |
| maximal consistent set | tập phù hợp tối đại |
| canonical model | mô hình chính tắc |
