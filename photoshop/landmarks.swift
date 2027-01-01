// Face landmarks in pixels of the input file (origin top-left), one JSON object per photo.
// usage: swift landmarks.swift photo.tif [photo2.tif ...]
import Foundation
import ImageIO
import Vision

for path in CommandLine.arguments.dropFirst() {
    guard let src = CGImageSourceCreateWithURL(URL(fileURLWithPath: path) as CFURL, nil),
          let full = CGImageSourceCopyPropertiesAtIndex(src, 0, nil) as? [CFString: Any],
          let fw = full[kCGImagePropertyPixelWidth] as? Double, let fh = full[kCGImagePropertyPixelHeight] as? Double,
          let img = CGImageSourceCreateThumbnailAtIndex(src, 0, [
            kCGImageSourceCreateThumbnailFromImageAlways: true,
            kCGImageSourceThumbnailMaxPixelSize: 3000] as CFDictionary) else { continue }
    let req = VNDetectFaceLandmarksRequest()
    try? VNImageRequestHandler(cgImage: img, options: [:]).perform([req])
    guard let f = (req.results ?? []).max(by: { $0.boundingBox.height < $1.boundingBox.height }), let l = f.landmarks else { continue }
    func px(_ r: VNFaceLandmarkRegion2D?) -> [[Int]] {
        (r?.pointsInImage(imageSize: CGSize(width: fw, height: fh)) ?? []).map { [Int($0.x), Int(fh - $0.y)] }
    }
    let b = f.boundingBox
    let out: [String: Any] = [
        "file": URL(fileURLWithPath: path).lastPathComponent, "size": [fw, fh], "yaw": f.yaw?.doubleValue ?? 0,
        "box": [Int(b.minX * fw), Int((1 - b.maxY) * fh), Int(b.maxX * fw), Int((1 - b.minY) * fh)],
        "contour": px(l.faceContour), "leftEye": px(l.leftEye), "rightEye": px(l.rightEye),
        "leftBrow": px(l.leftEyebrow), "rightBrow": px(l.rightEyebrow), "nose": px(l.nose), "lips": px(l.outerLips)]
    print(String(data: try! JSONSerialization.data(withJSONObject: out, options: [.sortedKeys]), encoding: .utf8)!)
}
