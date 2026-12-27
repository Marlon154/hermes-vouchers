# Using it

## What you can store

| Kind | For | Special |
|---|---|---|
| Voucher | A fixed value, such as 25 € for a restaurant | Value |
| Coupon | A discount, such as 20 % off shoes | Discount in words |
| Gift card | Money that you spend in parts | Balance and transactions |
| Loyalty card | A number the shop scans every time | Usually no expiry date |

Every item can have a shop, a code, a PIN, an expiry date, notes, and photos or PDF files up to 10 MB each.

## Add an item

**With the camera.** Tap **Scan** and hold the barcode in front of the camera. When it is read, the form shows the code.
Fill in the rest and save. Nothing is saved before that.

**From a photo.** Tap **Add**, then **From photo**. The photo is saved with the item, so you can always look up the
original.

**By hand.** Tap **Add**, type the code and choose the barcode type. If the shop only needs the text, choose
"No barcode". The plugin checks the code: a wrong digit in an EAN code is refused.

**By chat.** Send your agent a photo and say "save this voucher". The agent reads the barcode with the same decoder,
shows you what it understood, and saves only after you agree.

| What happens | What to do |
|---|---|
| No barcode found | Take the photo closer, sharper and without reflections, or type the code |
| Several barcodes found | Choose the right one |
| "This barcode cannot be redrawn" | Just save. The item shows its photo, which the shop can scan |
| A 12-digit code is refused as EAN-13 | It is an American UPC code. Put a `0` in front |

iPhones can store photos as HEIC, which is not supported. When you pick a photo on the page, the iPhone normally converts
it to JPEG. If you send it by chat, send it as a photo and not as a file.

## At the checkout

Open the item. The barcode always has a white background, also in dark mode, because scanners need the contrast. Turn up
the screen brightness if the scanner hesitates.

By chat, say "show me the code for …". The agent sends the barcode as a picture.

## Gift cards

The opening balance is set when you add the card. After that, the balance only changes through transactions:

- **Payment** lowers it. A payment above the balance is refused.
- **Top-up** raises it.
- **Correction** does either, for example `-3.20` when the shop reports a different balance.

By chat: "I paid 12.50 with the book gift card".

## Used, archived, deleted

*Used* and *archived* items leave the main list and get no reminders, but you can still find them with the filter and
make them active again. Deleting is final and only possible on the page, never by chat. Deleted items stay in the
backups for up to 14 days.

## Offline copy

At the bottom of the list, open **Offline copy on this device** and turn it on. The device then stores the codes of all
active items that have not expired.

1. Tap **Open offline page**.
2. Add that page to your home screen or bookmarks. This is the page to open when there is no connection. The normal
   Hermes page needs one.

Good to know:

- The copy is renewed whenever you open the Vouchers page or change something there. Changes made by chat reach it the
  next time you open the page.
- It works for 7 days after the last renewal. After that, the offline page deletes it when you open it.
- With several Hermes profiles, the copy holds the vouchers of the profile you opened last.
- PINs are left out unless you tick **Include PINs**.
- It is not encrypted by the plugin. Anyone who can unlock the device and open the page can see it. Use it on your own
  devices only.
- **Turn off and delete** removes everything from the device.
