from PIL import Image
import math

def save_as_ppm_p3(image, filename):
    width, height = image.size
    pixels = list(image.getdata())
    with open(filename, 'w') as f:
        f.write(f'P3\n{width} {height}\n255\n')
        for i, (r, g, b) in enumerate(pixels):
            f.write(f'{r} {g} {b} ')
            if (i + 1) % width == 0:
                f.write('\n')

def affine_transform(x, y, scale_x, scale_y, angle, shear_x, shear_y, center_x, center_y):
    x -= center_x
    y -= center_y
    x /= scale_x
    y /= scale_y
    x -= shear_x * y
    y -= shear_y * x
    rad = math.radians(angle)
    cos_a = math.cos(rad)
    sin_a = math.sin(rad)
    nx = x * cos_a - y * sin_a
    ny = x * sin_a + y * cos_a
    nx += center_x
    ny += center_y
    return nx, ny

def apply_affine_transform(input_image, scale_x=1.0, scale_y=1.0, angle=0.0,
                           shear_x=0.0, shear_y=0.0, interpolation='nearest'):
    width, height = input_image.size
    new_width = int(width * 1.5)
    new_height = int(height * 1.5)
    output_image = Image.new('RGB', (new_width, new_height), color='white')
    center_x_input = width / 2
    center_y_input = height / 2
    center_x_output = new_width / 2
    center_y_output = new_height / 2

    for y_out in range(new_height):
        for x_out in range(new_width):
            x_in, y_in = affine_transform(
                x_out, y_out,
                scale_x, scale_y, angle, shear_x, shear_y,
                center_x_output, center_y_output
            )
            x_in += (center_x_input - center_x_output)
            y_in += (center_y_input - center_y_output)

            if interpolation == 'nearest':
                x_nearest = min(max(0, round(x_in)), width - 1)
                y_nearest = min(max(0, round(y_in)), height - 1)
                if 0 <= x_nearest < width and 0 <= y_nearest < height:
                    pixel = input_image.getpixel((x_nearest, y_nearest))
                    output_image.putpixel((x_out, y_out), pixel)

            elif interpolation == 'bilinear':
                x_floor = math.floor(x_in)
                y_floor = math.floor(y_in)
                x_frac = x_in - x_floor
                y_frac = y_in - y_floor
                pixels = []
                weights = []
                for dy in range(2):
                    for dx in range(2):
                        x_pixel = x_floor + dx
                        y_pixel = y_floor + dy
                        if 0 <= x_pixel < width and 0 <= y_pixel < height:
                            pixels.append(input_image.getpixel((x_pixel, y_pixel)))
                            weight = ((1 - dx + (2 * dx - 1) * x_frac) *
                                      (1 - dy + (2 * dy - 1) * y_frac))
                            weights.append(weight)
                        else:
                            pixels.append((0, 0, 0))
                            weights.append(0)
                total_weight = sum(weights)
                if total_weight > 0:
                    r = sum(p[i] * w for p, w in zip(pixels, weights) for i in range(3)) / total_weight
                    g = sum(p[i] * w for p, w in zip(pixels, weights) for i in range(3)) / total_weight
                    b = sum(p[i] * w for p, w in zip(pixels, weights) for i in range(3)) / total_weight
                    output_image.putpixel((x_out, y_out),
                                          (int(r), int(g), int(b)))

            elif interpolation == 'bicubic':
                x_floor = math.floor(x_in)
                y_floor = math.floor(y_in)
                pixels = []
                for dy in range(-1, 3):
                    for dx in range(-1, 3):
                        x_pixel = x_floor + dx
                        y_pixel = y_floor + dy
                        if 0 <= x_pixel < width and 0 <= y_pixel < height:
                            pixels.append(input_image.getpixel((x_pixel, y_pixel)))
                        else:
                            pixels.append((0, 0, 0))
                def cubic_weight(t):
                    t = abs(t)
                    if t <= 1:
                        return 1 - 2 * t ** 2 + t ** 3
                    elif t < 2:
                        return 4 - 8 * t + 5 * t ** 2 - t ** 3
                    return 0
                weights = []
                total_weight = 0
                for dy in range(-1, 3):
                    for dx in range(-1, 3):
                        wx = cubic_weight(dx - (x_in - x_floor))
                        wy = cubic_weight(dy - (y_in - y_floor))
                        weight = wx * wy
                        weights.append(weight)
                        total_weight += weight
                if total_weight > 0:
                    r_sum = g_sum = b_sum = 0
                    for i in range(16):
                        r, g, b = pixels[i]
                        weight = weights[i]
                        r_sum += r * weight
                        g_sum += g * weight
                        b_sum += b * weight
                    r = int(r_sum / total_weight)
                    g = int(g_sum / total_weight)
                    b = int(b_sum / total_weight)
                    output_image.putpixel((x_out, y_out), (r, g, b))

    return output_image

def main():
    params = {
        'scale_x': 1.5,
        'scale_y': 1.5,
        'angle': 30,
        'shear_x': 0.2,
        'shear_y': 0.1
    }
    try:
        input_image = Image.open('winx.png').convert('RGB')
        print(f"Изображение загружено: {input_image.size[0]}x{input_image.size[1]}")
    except FileNotFoundError:
        print("Ошибка: файл input.png не найден")
        return
    except Exception as e:
        print(f"Ошибка при загрузке изображения: {e}")
        return

    methods = ['nearest', 'bilinear', 'bicubic']
    for method in methods:
        print(f"\nПрименяю {method} интерполяцию...")
        output_image = apply_affine_transform(
            input_image,
            **params,
            interpolation=method
        )
        ppm_filename = f'output_{method}.ppm'
        save_as_ppm_p3(output_image, ppm_filename)
        print(f"Сохранено: {ppm_filename} ({output_image.size[0]}x{output_image.size[1]})")
        png_filename = f'output_{method}.png'
        output_image.save(png_filename)
        print(f"Также сохранено: {png_filename}")

    print("\nВсе преобразования завершены!")

if __name__ == '__main__':
    main()