// Rastrovanie všetkých strán PDF cez CoreGraphics (rovnaký engine ako Preview) –
// kontrola output.pdf tak, ako ho skutočne vytlačí Preview. HTML náhľad v Playwrightu
// totiž artefakty Chromium PDF (biele obdĺžniky pri text-shadow s blur-om a pod.) neukáže.
// použitie: swift scripts/cgrender.swift output.pdf /tmp/cg [mierka]  → /tmp/cg-1.png, /tmp/cg-2.png, …
import Foundation
import CoreGraphics
import ImageIO

let args = CommandLine.arguments
guard args.count >= 3, let doc = CGPDFDocument(URL(fileURLWithPath: args[1]) as CFURL) else {
  FileHandle.standardError.write("použitie: swift cgrender.swift vstup.pdf prefix_vystupu [mierka]\n".data(using: .utf8)!)
  exit(1)
}
let prefix = args[2]
let scale: CGFloat = args.count > 3 ? CGFloat(Double(args[3]) ?? 2) : 2

for i in 1...doc.numberOfPages {
  guard let page = doc.page(at: i) else { continue }
  let box = page.getBoxRect(.mediaBox)
  let w = Int(box.width * scale), h = Int(box.height * scale)
  let cs = CGColorSpaceCreateDeviceRGB()
  guard let ctx = CGContext(data: nil, width: w, height: h, bitsPerComponent: 8, bytesPerRow: 0,
                            space: cs, bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue) else { continue }
  ctx.setFillColor(CGColor(gray: 1, alpha: 1))
  ctx.fill(CGRect(x: 0, y: 0, width: w, height: h))
  ctx.scaleBy(x: scale, y: scale)
  ctx.drawPDFPage(page)
  guard let img = ctx.makeImage(),
        let dest = CGImageDestinationCreateWithURL(URL(fileURLWithPath: "\(prefix)-\(i).png") as CFURL, "public.png" as CFString, 1, nil)
  else { continue }
  CGImageDestinationAddImage(dest, img, nil)
  CGImageDestinationFinalize(dest)
  print("\(prefix)-\(i).png \(w)x\(h)")
}
