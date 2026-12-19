"""相册模块：文件夹创建/列表/重命名/删除，图片上传/列表/删除"""
import os

import allure
import pytest
import yaml

from api.album_api import AlbumApi
from common.assert_handler import AssertHandler

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")

with open(os.path.join(DATA_DIR, "album_data.yaml"), "r", encoding="utf-8") as _f:
    ALBUM_DATA = yaml.safe_load(_f)


@allure.feature("相册模块")
class TestAlbumApi:

    @allure.story("创建相册文件夹")
    @pytest.mark.parametrize(
        "case", ALBUM_DATA["create_folder"]["cases"], ids=lambda c: c["case_name"]
    )
    def test_create_folder(self, client, case):
        """名称空、只有空格、超长、重名、排序越界"""
        resp = AlbumApi(client).create_folder(**case["json"])
        body = resp.json()

        a = AssertHandler()
        a.eq(body["code"], case["expect"]["code"], "业务码")
        if body["code"] == 200:
            a.eq(body["data"]["name"], case["json"]["name"], "相册名称一致")
            a.not_none(body["data"]["folder_id"], "返回 folder_id")
            a.eq(body["data"]["sort"], case["json"].get("sort", 0), "排序值一致")
        else:
            a.contains(body["msg"], case["expect"]["msg"], "错误提示")
        a.finish()

    @allure.story("查询相册列表")
    def test_list_folders(self, client):
        album = AlbumApi(client)
        album.create_folder("列表校验相册", sort=5)

        resp = album.list_folders()
        body = resp.json()

        a = AssertHandler()
        a.eq(body["code"], 200, "业务码")
        a.eq(body["data"]["total"], len(body["data"]["list"]), "total 与列表长度一致")
        a.gt(body["data"]["total"], 0, "相册总数")
        names = [f["name"] for f in body["data"]["list"]]
        a.contains(names, "列表校验相册", "新建相册出现在列表中")
        for f in body["data"]["list"]:
            a.not_none(f.get("image_count"), "列表项包含图片数量")
        a.finish()

    @allure.story("重命名相册")
    def test_rename_folder(self, client):
        album = AlbumApi(client)
        created = album.create_folder("待重命名相册").json()
        folder_id = created["data"]["folder_id"]

        resp = album.rename_folder(folder_id, "已重命名相册")
        body = resp.json()

        a = AssertHandler()
        a.eq(body["code"], 200, "业务码")
        a.eq(body["data"]["name"], "已重命名相册", "返回新名称")

        names = [f["name"] for f in album.list_folders().json()["data"]["list"]]
        a.contains(names, "已重命名相册", "列表中已是新名称")
        a.eq("待重命名相册" in names, False, "列表中不应再有旧名称")
        a.finish()

    @allure.story("重命名不存在的相册")
    def test_rename_folder_not_exist(self, client):
        resp = AlbumApi(client).rename_folder(999999, "任意名称")
        body = resp.json()

        a = AssertHandler()
        a.eq(body["code"], 404, "业务码")
        a.contains(body["msg"], "不存在", "错误提示")
        a.finish()

    @allure.story("重命名为已存在的名称")
    def test_rename_folder_duplicate(self, client):
        album = AlbumApi(client)
        created = album.create_folder("重名测试相册").json()
        folder_id = created["data"]["folder_id"]

        resp = album.rename_folder(folder_id, "自动化测试相册")
        body = resp.json()

        a = AssertHandler()
        a.eq(body["code"], 409, "业务码")
        a.contains(body["msg"], "已存在", "错误提示")
        a.finish()

    @allure.story("删除空相册")
    def test_delete_empty_folder(self, client):
        album = AlbumApi(client)
        created = album.create_folder("待删除空相册").json()
        folder_id = created["data"]["folder_id"]

        resp = album.delete_folder(folder_id)
        body = resp.json()

        a = AssertHandler()
        a.eq(body["code"], 200, "删除成功")
        a.eq(body["data"]["folder_id"], folder_id, "返回被删除的相册ID")

        names = [f["name"] for f in album.list_folders().json()["data"]["list"]]
        a.eq("待删除空相册" in names, False, "删除后列表中不应再有该相册")
        a.finish()

    @allure.story("删除仍有图片的相册")
    def test_delete_folder_with_images(self, client):
        # 预置数据：相册 1001 下有一张图片 2001
        resp = AlbumApi(client).delete_folder(1001)
        body = resp.json()

        a = AssertHandler()
        a.eq(body["code"], 409, "业务码")
        a.contains(body["msg"], "仍有图片", "错误提示")
        a.finish()

    @allure.story("上传图片")
    @pytest.mark.parametrize(
        "case", ALBUM_DATA["upload_image"]["cases"], ids=lambda c: c["case_name"]
    )
    def test_upload_image(self, client, case):
        """格式白名单、大小上限、越权访问"""
        resp = AlbumApi(client).upload(**case["json"])
        body = resp.json()

        a = AssertHandler()
        a.eq(body["code"], case["expect"]["code"], "业务码")
        if body["code"] == 200:
            a.eq(body["data"]["folder_id"], case["json"]["folder_id"], "归属相册正确")
            a.not_none(body["data"]["img_id"], "返回 img_id")
            a.eq(body["data"]["img_name"], case["json"]["img_name"], "图片名称一致")
        else:
            a.contains(body["msg"], case["expect"]["msg"], "错误提示")
        a.finish()

    @allure.story("查询相册内图片")
    def test_list_images(self, client):
        album = AlbumApi(client)
        album.upload(1001, "list_check.png", size_kb=512)

        resp = album.list_images(1001)
        body = resp.json()

        a = AssertHandler()
        a.eq(body["code"], 200, "业务码")
        a.eq(body["data"]["total"], len(body["data"]["list"]), "total 与列表长度一致")
        a.gt(body["data"]["total"], 0, "图片总数")
        names = [i["img_name"] for i in body["data"]["list"]]
        a.contains(names, "list_check.png", "刚上传的图片在列表中")
        a.finish()

    @allure.story("查询不存在相册的图片")
    def test_list_images_folder_not_exist(self, client):
        resp = AlbumApi(client).list_images(999999)
        body = resp.json()

        a = AssertHandler()
        a.eq(body["code"], 403, "业务码")
        a.contains(body["msg"], "无权访问", "错误提示")
        a.finish()

    @allure.story("删除图片")
    def test_delete_image(self, client):
        """先上传再删除，同时验证重复删除的幂等性"""
        album = AlbumApi(client)

        created = album.upload(1001, "to_delete.jpg").json()
        img_id = created["data"]["img_id"]

        resp = album.delete(img_id)
        body = resp.json()
        a = AssertHandler()
        a.eq(body["code"], 200, "删除成功")
        a.eq(body["data"]["img_id"], img_id, "返回被删除的图片ID")
        a.finish()

        again = album.delete(img_id).json()
        a2 = AssertHandler()
        a2.eq(again["code"], 400, "重复删除返回400")
        a2.contains(again["msg"], "不存在", "错误提示")
        a2.finish()

    @allure.story("排序值边界与列表升序")
    def test_list_sort_boundary(self, client):
        """sort 取 0 与 100 两端，列表按 sort 升序排列"""
        album = AlbumApi(client)
        album.create_folder("排序最小相册", sort=0)
        max_sort = album.create_folder("排序最大相册", sort=100).json()["data"]

        body = album.list_folders().json()

        a = AssertHandler()
        a.eq(body["code"], 200, "业务码")
        sorts = [f["sort"] for f in body["data"]["list"]]
        a.eq(sorts, sorted(sorts), "列表按排序值升序")
        a.eq(
            body["data"]["list"][-1]["folder_id"], max_sort["folder_id"], "sort=100 的相册排在最后"
        )
        a.finish()

    @allure.story("删除相册后列表一致性")
    def test_list_consistency_after_delete(self, client):
        """删除相册后 total 递减 1，列表长度与 total 一致，相册名与 ID 都不再出现"""
        album = AlbumApi(client)
        created = album.create_folder("删除一致性相册").json()["data"]

        before = album.list_folders().json()["data"]
        a0 = AssertHandler()
        a0.contains(
            [f["folder_id"] for f in before["list"]], created["folder_id"], "删除前相册在列表中"
        )
        a0.finish()

        deleted = album.delete_folder(created["folder_id"]).json()
        after = album.list_folders().json()["data"]

        a = AssertHandler()
        a.eq(deleted["code"], 200, "删除成功")
        a.eq(after["total"], before["total"] - 1, "total 递减 1")
        a.eq(after["total"], len(after["list"]), "total 与列表长度一致")
        a.eq(
            created["folder_id"] in [f["folder_id"] for f in after["list"]],
            False,
            "被删相册ID不在列表中",
        )
        a.eq(created["name"] in [f["name"] for f in after["list"]], False, "被删名称不在列表中")
        a.finish()

    @allure.story("排序中间值的列表位置")
    def test_sort_middle_value_order(self, client):
        """sort 取中间值 50：排在 30 之后、100 之前；两本同为 50 的相册相邻，先建的在前"""
        album = AlbumApi(client)
        first_50 = album.create_folder("中段排序相册A", sort=50).json()["data"]
        mid_30 = album.create_folder("中段排序相册B", sort=30).json()["data"]
        second_50 = album.create_folder("中段排序相册C", sort=50).json()["data"]
        max_100 = album.create_folder("中段排序相册D", sort=100).json()["data"]

        items = album.list_folders().json()["data"]["list"]
        pos = {f["folder_id"]: i for i, f in enumerate(items)}

        a = AssertHandler()
        a.gt(pos[first_50["folder_id"]], pos[mid_30["folder_id"]], "sort=50 排在 sort=30 之后")
        a.gt(pos[max_100["folder_id"]], pos[second_50["folder_id"]], "sort=50 排在 sort=100 之前")
        a.eq(pos[second_50["folder_id"]], pos[first_50["folder_id"]] + 1, "两个 sort=50 相邻")
        a.gt(second_50["folder_id"], first_50["folder_id"], "同排序值时 folder_id 递增")
        a.finish()

    @allure.story("删除图片后相册图片数量回落")
    def test_image_count_after_delete(self, client):
        """上传使 image_count 递增，删除后回落到上传前的值，图片列表总数同步减少"""
        album = AlbumApi(client)

        def folder_of(folder_id):
            return next(
                f
                for f in album.list_folders().json()["data"]["list"]
                if f["folder_id"] == folder_id
            )

        before = folder_of(1001)["image_count"]
        before_images = album.list_images(1001).json()["data"]["total"]

        img_id = album.upload(1001, "count_delete.jpg").json()["data"]["img_id"]
        uploaded = folder_of(1001)["image_count"]

        album.delete(img_id).json()
        after = folder_of(1001)["image_count"]
        after_images = album.list_images(1001).json()["data"]["total"]

        a = AssertHandler()
        a.eq(uploaded, before + 1, "上传后 image_count 递增 1")
        a.eq(after, before, "删除后 image_count 回落到原值")
        a.eq(after_images, before_images, "相册内图片总数同步回落")
        a.finish()

    @allure.story("上传后相册图片数量递增")
    def test_image_count_after_upload(self, client):
        """列表里的 image_count 随上传同步变化"""
        album = AlbumApi(client)

        def count_of(folder_id):
            return next(
                f["image_count"]
                for f in album.list_folders().json()["data"]["list"]
                if f["folder_id"] == folder_id
            )

        before = count_of(1001)
        album.upload(1001, "count_check.jpg")
        after = count_of(1001)

        a = AssertHandler()
        a.eq(after, before + 1, "image_count 递增 1")
        a.finish()

    @allure.story("重命名后保留图片数量")
    def test_image_count_kept_after_rename(self, client):
        """改名只换名称，图片仍按 folder_id 归属原相册，image_count 与图片总数都不变"""
        album = AlbumApi(client)
        folder_id = album.create_folder("改名计数相册").json()["data"]["folder_id"]
        album.upload(folder_id, "keep_one.jpg")
        album.upload(folder_id, "keep_two.png")

        def folder_of(fid):
            return next(
                f
                for f in album.list_folders().json()["data"]["list"]
                if f["folder_id"] == fid
            )

        before_count = folder_of(folder_id)["image_count"]
        before_images = album.list_images(folder_id).json()["data"]["total"]

        renamed = album.rename_folder(folder_id, "改名后计数相册").json()
        after = folder_of(folder_id)
        after_images = album.list_images(folder_id).json()["data"]["total"]

        a = AssertHandler()
        a.eq(renamed["code"], 200, "业务码")
        a.eq(before_count, 2, "预置两张图片")
        a.eq(after["name"], "改名后计数相册", "列表内的新名称")
        a.eq(after["image_count"], before_count, "重命名后 image_count 不变")
        a.eq(after_images, before_images, "相册内图片总数不变")
        a.finish()

    @allure.story("同名图片重复上传")
    def test_duplicate_image_name_upload(self, client):
        """同一相册内不按名称去重：同名图片各自生成 img_id，图片计数累加"""
        album = AlbumApi(client)
        folder_id = album.create_folder("同名上传相册").json()["data"]["folder_id"]

        first = album.upload(folder_id, "repeat_name.jpg").json()
        second = album.upload(folder_id, "repeat_name.jpg").json()

        a = AssertHandler()
        a.eq(first["code"], 200, "第一次上传业务码")
        a.eq(second["code"], 200, "第二次上传业务码")
        a.eq(first["data"]["img_name"], second["data"]["img_name"], "两次上传名称一致")
        a.eq(
            first["data"]["img_id"] != second["data"]["img_id"], True, "两次上传生成不同 img_id"
        )
        a.finish()

        images = album.list_images(folder_id).json()["data"]
        a2 = AssertHandler()
        a2.eq(images["total"], 2, "同名图片都留在相册内")
        a2.eq(
            len([i for i in images["list"] if i["img_name"] == "repeat_name.jpg"]),
            2,
            "列表中同名记录为两条",
        )
        a2.finish()
